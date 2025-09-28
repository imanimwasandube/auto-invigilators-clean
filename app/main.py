from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from typing import List
import os
import tempfile
import uuid
import logging
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware

from app.utils.docx_processor import process_docx_file
from app.utils.pdf_generator import generate_pdf
from app.routes import invigilators, venues

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("app.log")
    ]
)
logger = logging.getLogger(__name__)

# Create FastAPI app with detailed metadata for Swagger UI
app = FastAPI(
    title="Invigilation Assignment System",
    description="""
    A system for automatically assigning invigilators and venues to exams.
    
    Upload a DOCX file with exam schedules, provide lists of available invigilators and venues,
    and the system will generate a PDF with assigned invigilators and venues, ensuring fair distribution.
    
    ## Resource Allocation
    
    - Each exam is assigned exactly 2 invigilators
    - Each exam is assigned exactly 1 venue
    - Workload is balanced - invigilators with fewer assignments are prioritized
    - Venue usage is balanced - venues with fewer assignments are prioritized
    
    ### Excess Resources
    
    - If you provide more invigilators than needed (2 × number of exams), some may not be assigned
    - If you provide more venues than the number of exams, some venues will remain unused
    """,
    version="1.0.0",
    contact={
        "name": "Invigilation System Support",
        "email": "support@example.com",
    },
    license_info={
        "name": "MIT License",
        "url": "https://opensource.org/licenses/MIT",
    },
)

# Add CORS middleware to allow requests from any origin
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(invigilators.router, prefix="/api", tags=["invigilators"])
app.include_router(venues.router, prefix="/api", tags=["venues"])

# Mount static files
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Create uploads directory if it doesn't exist
os.makedirs("uploads", exist_ok=True)
os.makedirs("results", exist_ok=True)

@app.get("/", response_class=HTMLResponse, summary="Get the HTML frontend",
    description="Returns the HTML frontend for the Invigilation Assignment System.")
async def root():
    # Read file synchronously for Python 3.6 compatibility
    try:
        with open("app/templates/index.html", "r") as f:
            html_content = f.read()
        return html_content
    except Exception as e:
        logger.exception("Error serving index.html")
        raise HTTPException(status_code=500, detail=f"Server error: {str(e)}")

@app.post("/process", 
    summary="Process a DOCX file and generate a PDF with assigned invigilators and venues",
    description="""
    Takes a DOCX file containing an exam schedule, lists of available invigilators and venues,
    and returns a PDF with invigilators and venues assigned to each exam.
    
    The system assigns two invigilators to each exam and ensures that invigilators are assigned fairly,
    prioritizing those with fewer assignments.
    
    **Note on excess resources:**
    - If you provide more invigilators than needed (2 × number of exams), some will not be assigned
    - If you provide more venues than exams, some venues will not be used
    - The system prioritizes fair workload distribution for both invigilators and venues
    """,
    response_description="PDF file with the invigilation schedule")
async def process_file(
    docx_file: UploadFile = File(..., description="DOCX file containing the exam schedule"),
    invigilators: str = Form(..., description="Comma-separated list of available invigilators (e.g., 'Dr. John Doe, Dr. Jane Smith')")
):
    logger.info(f"Processing request with file: {docx_file.filename}")
    
    # Validate file
    if not docx_file.filename.endswith(".docx"):
        logger.warning(f"Invalid file type: {docx_file.filename}")
        raise HTTPException(status_code=400, detail="Only DOCX files are supported")
    
    # Parse invigilators from form input
    # Format: Name1, Name2, Name3
    invigilator_list = [name.strip() for name in invigilators.split(',') if name.strip()]
    
    logger.info(f"Invigilators provided: {len(invigilator_list)}")
    
    if not invigilator_list:
        logger.warning("No invigilators provided")
        raise HTTPException(status_code=400, detail="No invigilators provided")
    
    # Save uploaded file - using a more Python 3.6 compatible approach
    temp_file_path = f"uploads/{uuid.uuid4()}.docx"
    try:
        content = await docx_file.read()
        logger.info(f"Read {len(content)} bytes from uploaded file")
        
        with open(temp_file_path, "wb") as buffer:
            buffer.write(content)
        logger.info(f"Saved uploaded file to {temp_file_path}")
        
        # Process the DOCX and extract the exam schedule
        logger.info("Extracting exam schedule from DOCX")
        try:
            exam_schedule = process_docx_file(temp_file_path)
            logger.info(f"Successfully extracted {len(exam_schedule)} exam entries")
        except Exception as e:
            logger.exception("Error processing DOCX file")
            raise HTTPException(status_code=400, detail=f"Error processing DOCX file: {str(e)}")
        
        # Generate the PDF with assigned invigilators and venues
        logger.info("Generating PDF with assignments")
        try:
            output_pdf_path = f"results/{uuid.uuid4()}.pdf"
            generate_pdf(exam_schedule, invigilator_list, output_pdf_path)
            logger.info(f"PDF generated successfully: {output_pdf_path}")
        except Exception as e:
            logger.exception("Error generating PDF")
            raise HTTPException(status_code=500, detail=f"Error generating PDF: {str(e)}")
        
        # Return the generated PDF
        logger.info("Returning PDF file")
        return FileResponse(
            path=output_pdf_path,
            filename="invigilator_schedule.pdf",
            media_type="application/pdf"
        )
    except Exception as e:
        logger.exception(f"Unexpected error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")
    finally:
        # Clean up
        if os.path.exists(temp_file_path):
            try:
                os.remove(temp_file_path)
                logger.info(f"Cleaned up temporary file: {temp_file_path}")
            except Exception as e:
                logger.warning(f"Failed to remove temporary file: {temp_file_path}, error: {str(e)}") 