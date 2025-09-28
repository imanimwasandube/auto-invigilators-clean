# Invigilation Assignment System

A FastAPI-based system for automatically assigning invigilators and venues to exams.

## Features

- Upload a DOCX file with exam schedules (without invigilators and venues)
- Input available invigilators and venues
- Automatically assigns invigilators and venues ensuring no invigilator is overloaded
- Generates a PDF with the complete invigilation schedule
- Handles multiple tables and pages in DOCX files
- Sorts entries by date and time

## Requirements

- Python 3.6+
- FastAPI
- Uvicorn
- Python-multipart
- Python-docx
- PyPDF2
- ReportLab

## Installation

1. Clone this repository:
```bash
git clone https://github.com/yourusername/auto-invigilators.git
cd auto-invigilators
```

2. Create a virtual environment:
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

3. Install the required packages:
```bash
pip install -r requirements.txt
```

## Usage

### Web Interface

1. Start the server:
```bash
python run.py
```

2. Open your browser and go to http://localhost:8000

3. Upload your DOCX file, enter the available invigilators and venues, and click "Generate Invigilation Schedule"

4. The system will automatically generate and download a PDF with the assigned invigilators and venues

#### Web Interface Details

The web interface provides a simple and intuitive way to use the system:

- **File Upload**: Upload your DOCX file containing the exam schedule
- **Invigilators Input**: Enter a comma-separated list of available invigilators (e.g., "Dr. John Doe, Dr. Jane Smith")
- **Venues Input**: Enter a comma-separated list of available venues (e.g., "D01, B310, B305")
- **Submit Button**: Click "Generate Invigilation Schedule" to create and download the PDF

The interface is designed to be responsive and works well on both desktop and mobile devices.

### API Usage

The system can also be used programmatically via its API.

#### API Endpoints

- `GET /` - Returns the HTML frontend
- `POST /process` - Processes a DOCX file and returns a PDF with assigned invigilators and venues

#### Using the API with curl

```bash
curl -X POST \
  http://localhost:8000/process \
  -H "Content-Type: multipart/form-data" \
  -F "docx_file=@example_files/2023_2024 Invigilation.docx" \
  -F "invigilators=Dr. John Doe, Dr. Jane Smith, Prof. Alan Turing" \
  -F "venues=D01, B310, B305, B307, B302" \
  --output invigilator_schedule.pdf
```

#### Using the API with Python

```python
import requests

url = "http://localhost:8000/process"

files = {
    "docx_file": open("example_files/2023_2024 Invigilation.docx", "rb")
}

data = {
    "invigilators": "Dr. John Doe, Dr. Jane Smith, Prof. Alan Turing",
    "venues": "D01, B310, B305, B307, B302"
}

response = requests.post(url, files=files, data=data)

if response.status_code == 200:
    with open("invigilator_schedule.pdf", "wb") as f:
        f.write(response.content)
    print("PDF generated successfully")
else:
    print(f"Error: {response.json()['detail']}")
```

#### API Documentation

FastAPI automatically generates interactive API documentation at:
- http://localhost:8000/docs (Swagger UI)
- http://localhost:8000/redoc (ReDoc)

You can use these interfaces to explore and test the API directly in your browser.

## Input Format

- **DOCX File**: Should contain a table with exam schedule (day, time, course)
- **Invigilators**: Comma-separated list of names (e.g., "Dr. John Doe, Dr. Jane Smith")
- **Venues**: Comma-separated list of venue names (e.g., "D01, B310, B305")

### DOCX File Format Requirements

The system is designed to work with DOCX files containing exam schedules in tabular format. The file should:

1. **Contain tables** with exam information
2. **Include necessary columns** that can be identified as:
   - Day information (e.g., "Monday 15/07/2024")
   - Time information (e.g., "15:00-18:00")
   - Course code information (e.g., "CS212", "IS285")

The system can handle:
- Multiple tables across multiple pages
- Tables with varying column orders
- Cells with multiple course codes
- Various time formats (will be standardized to 24-hour format)

#### Example Table Format

| Day               | Time         | Course | ... |
|-------------------|--------------|--------|-----|
| Monday 15/07/2024 | 15:00-18:00  | IS285  | ... |
| Monday 15/07/2024 | 07:30-10:30  | CS212  | ... |
| Tuesday 16/07/2024| 11:30-14:30  | IS274  | ... |

The system is flexible and can identify relevant information even if the table structure varies.

## Assignment Logic

- Each exam is assigned two invigilators
- Invigilators are assigned to balance the workload (those with fewer assignments are prioritized)
- Venues are assigned to balance usage (venues with fewer assignments are prioritized)
- The system ensures all requirements are met while balancing the load

### Handling Excess Resources

When there are more invigilators or venues than needed:

- **Excess Invigilators**: The system only assigns two invigilators per exam. If there are more invigilators than needed (2 × number of exams), some may not be assigned to any exam. The system prioritizes fair workload distribution.

- **Excess Venues**: Only one venue is assigned per exam. If there are more venues than the total number of exams, some venues will remain unused. The system tries to balance venue usage.

- **Priority System**: Both invigilators and venues are assigned based on current workload - those with fewer assignments are prioritized for new assignments, ensuring balanced distribution.

### Handling Insufficient Resources

When there are fewer resources than required:

- **Insufficient Invigilators**: If there are fewer than 2 invigilators per exam, some invigilators will need to handle multiple exams. The system will still attempt to distribute the workload as evenly as possible, but some invigilators will necessarily have more assignments than others.

- **Insufficient Venues**: If there are fewer venues than the number of exams, some venues will be used multiple times. The system will try to distribute exams across the available venues while ensuring no venue is assigned to multiple exams occurring at the same time.

- **Minimal Requirements**: At minimum, you need at least 1 invigilator and 1 venue to generate a schedule, though this is not recommended for practical use. For optimal results, provide at least 2 invigilators per exam and 1 venue per exam.

- **Scheduling Conflicts**: The system now checks for time conflicts when assigning invigilators and venues. It prioritizes assigning invigilators and venues that are not already booked for exams at the same time. If there are not enough available invigilators or venues for a specific time slot, the system will log warnings and fall back to using resources with conflicts as a last resort. All conflicts are logged and summarized at the end of the assignment process.

## Project Structure

```
auto-invigilators/
├── app/                        # Main application code
│   ├── utils/                 # Utility modules
│   │   ├── docx_processor.py  # DOCX parsing logic
│   │   └── pdf_generator.py   # PDF generation logic
│   ├── templates/             # HTML templates
│   ├── static/                # Static files (CSS, JS)
│   └── main.py                # FastAPI application
├── example_files/             # Example DOCX and PDF files
├── uploads/                   # Temporary upload directory
├── results/                   # Generated PDF results
├── requirements.txt           # Dependencies
├── run.py                     # Application entry point
└── README.md                  # This file
```
"This project's goal is to meet the requirments for the COICT invigilation assignment system as a part of the Final Year Project requirments.
## License

MIT 