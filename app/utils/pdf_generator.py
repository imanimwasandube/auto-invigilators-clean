from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from typing import List, Dict
import random
import logging
from app.utils.docx_processor import ExamEntry

# Set up logging
logger = logging.getLogger(__name__)

def assign_invigilators(
    exam_entries: List[ExamEntry],
    invigilators: List[str]
) -> None:
    logger.info(f"Starting assignment process for {len(exam_entries)} exams, " 
                f"{len(invigilators)} invigilators")
    
    # Dictionary to track invigilator assignments
    invigilator_assignments = {invigilator: [] for invigilator in invigilators}
    
    # Process each exam entry
    for i, entry in enumerate(exam_entries):
        logger.info(f"Processing exam {i+1}/{len(exam_entries)}: {entry.course} at {entry.venue} on {entry.day} at {entry.time}")
        
        # Find available invigilators (those with fewest assignments so far)
        available_invigilators = sorted(
            invigilator_assignments.items(),
            key=lambda x: len(x[1])
        )
        
        # Determine the number of invigilators needed based on the venue
        num_invigilators_needed = 3 if entry.venue == "D01" else 2
        
        # Select the required number of invigilators (with the fewest assignments)
        selected_invigilators = [invig[0] for invig in available_invigilators[:num_invigilators_needed]]
        logger.info(f"Selected {len(selected_invigilators)} invigilators: {selected_invigilators}")
        
        # Update entry
        entry.invigilators = selected_invigilators
        
        # Update assignment trackers
        for invig in selected_invigilators:
            invigilator_assignments[invig].append(entry)
    
    # Log assignment summary
    logger.info("Assignment summary:")
    for invig, assignments in invigilator_assignments.items():
        logger.info(f"Invigilator '{invig}' assigned to {len(assignments)} exams")
    
    return exam_entries

def format_time_for_display(time_str):
    """
    Ensure time is displayed in proper 24-hour format.
    Handles formats like:
    - 15:00-18:00
    - 9:00-11:00
    - 7:30-10:30
    """
    if not time_str:
        return ""
    
    try:
        # Split into start and end times
        parts = time_str.split('-')
        if len(parts) != 2:
            return time_str  # Return as is if not in expected format
        
        start_time, end_time = parts
        
        # Format each part to ensure proper 24-hour display
        def format_part(time_part):
            if ':' not in time_part:
                return time_part
            
            hours, minutes = map(int, time_part.strip().split(':'))
            return f"{hours:02d}:{minutes:02d}"
        
        formatted_start = format_part(start_time)
        formatted_end = format_part(end_time)
        
        return f"{formatted_start}-{formatted_end}"
    except Exception:
        # If any error occurs, return the original string
        return time_str

def generate_pdf(
    exam_entries: List[ExamEntry],
    invigilators: List[str],
    output_path: str
) -> None:
    logger.info(f"Generating PDF at {output_path}")
    
    # Assign invigilators
    assign_invigilators(exam_entries, invigilators)
    
    # Create PDF document
    logger.info("Creating PDF document")
    doc = SimpleDocTemplate(output_path, pagesize=A4)
    styles = getSampleStyleSheet()
    
    # Create title style
    title_style = ParagraphStyle(
        'Title',
        parent=styles['Heading1'],
        fontSize=14,
        alignment=1,  # Center alignment
        spaceAfter=0.2 * inch
    )
    
    # Create elements list
    elements = []
    
    # Add title
    logger.info("Adding title to PDF")
    title = Paragraph(
        "College of Information and Communication Technologies (CoICT)<br/>"
        "Department of Computer Science and Engineering<br/>"
        "Second Semester University Examination - 2023/2024<br/>"
        "Invigilation Timetable - Undergraduate",
        title_style
    )
    elements.append(title)
    elements.append(Spacer(1, 0.2 * inch))
    
    # Create table data
    logger.info("Creating table for PDF")
    table_data = [
        ["Day", "Time", "Course", "Venue", "Invigilators"]
    ]
    
    # Add exam entries to table
    for entry in exam_entries:
        table_data.append([
            entry.day,
            format_time_for_display(entry.time),
            entry.course,
            entry.venue,
            ", ".join(entry.invigilators)
        ])
    
    # Create table with specific column widths
    col_widths = [140, 80, 60, 60, 200]  # Adjusted for better display
    table = Table(table_data, repeatRows=1, colWidths=col_widths)
    
    # Define custom colors to match the example
    header_bg = colors.Color(0.85, 0.85, 0.85)  # Light gray for header
    row_bg = colors.white
    border_color = colors.black
    
    # Style the table to match the desired format
    logger.info("Styling table")
    style = TableStyle([
        # Header row styling
        ('BACKGROUND', (0, 0), (-1, 0), header_bg),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        ('TOPPADDING', (0, 0), (-1, 0), 8),
        
        # Content rows styling
        ('BACKGROUND', (0, 1), (-1, -1), row_bg),
        ('ALIGN', (0, 1), (3, -1), 'CENTER'),  # Center-align day, time, course, venue
        ('ALIGN', (4, 1), (4, -1), 'LEFT'),    # Left-align invigilators column
        ('FONTSIZE', (0, 1), (-1, -1), 9),
        
        # Border styling
        ('GRID', (0, 0), (-1, -1), 0.5, border_color),
        ('BOX', (0, 0), (-1, -1), 1, border_color),
        ('LINEBELOW', (0, 0), (-1, 0), 1, border_color),  # Thicker line below header
        
        # Row height
        ('BOTTOMPADDING', (0, 1), (-1, -1), 4),
        ('TOPPADDING', (0, 1), (-1, -1), 4),
    ])
    
    # Add alternating row colors for better readability
    for i in range(1, len(table_data)):
        if i % 2 == 0:
            style.add('BACKGROUND', (0, i), (-1, i), colors.Color(0.95, 0.95, 0.95))
    
    table.setStyle(style)
    elements.append(table)
    
    # Add footnote
    elements.append(Spacer(1, 0.5 * inch))
    footnote_style = styles["Normal"]
    footnote_style.fontSize = 8
    
    footnote = Paragraph(
        "Generated automatically by Invigilation Assignment System",
        footnote_style
    )
    elements.append(footnote)
    
    # Build the PDF
    logger.info("Building final PDF")
    doc.build(elements)
    
    logger.info(f"PDF generation completed: {output_path}")
    return output_path 