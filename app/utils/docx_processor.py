import docx
from datetime import datetime
from typing import List, Dict, Any
import logging
import re

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ExamEntry:
    def __init__(self, day: str, time: str, course: str, venue: str = "", invigilators: List[str] = None):
        self.day = day
        self.time = time
        self.course = course
        self.venue = venue
        self.invigilators = invigilators or []
    
    def __str__(self):
        return f"{self.day} - {self.time} - {self.course} - {self.venue} - {', '.join(self.invigilators)}"
    
    def get_unique_key(self):
        """Return a unique key that includes venue"""
        return f"{self.day}-{self.time}-{self.course}-{self.venue}"

def contains_day_name(text):
    """Check if a string contains a day name"""
    day_names = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
    return any(day in text.lower() for day in day_names)

def is_course_code(text):
    """Check if a string appears to be a course code"""
    # Remove any whitespace and newlines for cleaner comparison
    text = text.strip().replace('\n', '')
    
    # Most common pattern: 2-4 letters followed by 3 digits (e.g., CS101, INFO243)
    if re.match(r'^[A-Z]{2,4}\d{3}$', text):
        return True
    
    # Also check for patterns with spaces (e.g., "CS 101")
    if re.match(r'^[A-Z]{2,4}\s*\d{3}$', text):
        return True
    
    # Check for course codes within larger text
    match = re.search(r'([A-Z]{2,4}\d{3})', text)
    if match:
        return True
    
    return False

def extract_course_code(text):
    """Extract course code from text"""
    text = text.strip().replace('\n', ' ')
    
    # Try exact match first
    if re.match(r'^[A-Z]{2,4}\d{3}$', text):
        return text
    
    # Try with spaces
    if re.match(r'^[A-Z]{2,4}\s*\d{3}$', text):
        return text.replace(' ', '')
    
    # Extract course code from text
    match = re.search(r'([A-Z]{2,4}\d{3})', text)
    if match:
        return match.group(1)
    
    return None

def extract_time(text):
    """
    Extract time format from text.
    Handles formats like:
    - 15:00-18:00 (24-hour)
    - 9:00-11:00 (without leading zero)
    - 7:30-10:30 (without leading zero)
    - 09:00-11:00 (with leading zero)
    """
    text = text.strip().replace('\n', ' ')
    
    # First try standard format HH:MM-HH:MM
    match = re.search(r'(\d{1,2}:\d{2}-\d{1,2}:\d{2})', text)
    if match:
        return match.group(1)
    
    # Try to match individual times and combine them
    start_match = re.search(r'(\d{1,2}[:\.]\d{2})\s*(?:hrs|am|pm)?', text)
    end_match = re.search(r'(?:to|-)?\s*(\d{1,2}[:\.]\d{2})\s*(?:hrs|am|pm)?', text)
    
    if start_match and end_match:
        start_time = start_match.group(1).replace('.', ':')
        end_time = end_match.group(1).replace('.', ':')
        return f"{start_time}-{end_time}"
    
    return None

def extract_venue(text):
    """Extract venue information from text"""
    text = text.strip().replace('\n', ' ')
    
    # Look for common venue patterns like B310, B305, D01
    # Pattern for letter followed by 2-3 digits (e.g., B310, D01)
    match = re.search(r'\b([A-Z]\d{1,3})\b', text)
    if match:
        return match.group(1)
    
    return None

def extract_invigilators(text):
    """Extract invigilator names from text"""
    text = text.strip().replace('\n', ' ')
    
    # Look for titles followed by names
    invigilators = []
    
    # Pattern for titles like Dr., Mr., Ms., etc. followed by names
    # This matches patterns like "Dr. Jimmy Mbelwa", "Ms Lilian Mkonyi"
    matches = re.findall(r'(?:Dr\.?|Mr\.?|Mrs\.?|Ms\.?|Prof\.?)\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*', text)
    
    if matches:
        invigilators.extend(matches)
    
    return invigilators

def extract_courses_and_times_from_cell(text: str) -> List[tuple]:
    """
    Extract multiple course codes and their associated times from cell text.
    Returns a list of (course, time) tuples.
    """
    if not text:
        return []
        
    text = text.strip().replace('\n', ' ')
    results = []
    
    # Split text by common delimiters
    lines = [line.strip() for line in re.split(r'[,;\n]', text) if line.strip()]
    
    for line in lines:
        course = extract_course_code(line)
        time = extract_time(line)
        if course:
            results.append((course, time))
    
    return results

def process_cell_content(cell_text: str, current_time: str = None) -> List[tuple]:
    """
    Process cell content that might contain multiple courses.
    Returns a list of (course, time) tuples.
    """
    results = []
    courses_and_times = extract_courses_and_times_from_cell(cell_text)
    
    for course, time in courses_and_times:
        # If no time found for this course but we have a current time, use it
        if not time and current_time:
            time = current_time
        results.append((course, time))
    
    return results

def extract_exam_entries_from_nonstandard_table(doc) -> List[ExamEntry]:
    """
    Handle non-standard table format where columns might be in different order
    and day information might be in unexpected places.
    """
    entries = []
    unique_entries = {}
    
    if not doc.tables:
        logger.error("No tables found in the document")
        raise ValueError("No tables found in the document")
    
    main_table = doc.tables[0]
    num_rows = len(main_table.rows)
    num_cols = len(main_table.rows[0].cells) if num_rows > 0 else 0
    
    logger.info(f"Processing non-standard table with {num_rows} rows and {num_cols} columns")
    
    # First, try to find column indices for Day, Time, Course, Venue, Invigilators
    header_indices = {}
    if num_rows > 0:
        header_row = main_table.rows[0]
        for idx, cell in enumerate(header_row.cells):
            text = cell.text.strip().lower()
            if "day" in text:
                header_indices["day"] = idx
            elif "time" in text:
                header_indices["time"] = idx
            elif "course" in text:
                header_indices["course"] = idx
            elif "venue" in text:
                header_indices["venue"] = idx
            elif "invigilator" in text:
                header_indices["invigilators"] = idx
    
    logger.info(f"Identified header columns: {header_indices}")
    
    # First, try to find the day information in the document
    days = {}  # Will store day name and row indices where it appears
    current_day = None
    current_time = None
    
    # Find all cells containing day names
    for row_idx in range(num_rows):
        row = main_table.rows[row_idx]
        for col_idx, cell in enumerate(row.cells):
            text = cell.text.strip()
            if contains_day_name(text):
                logger.info(f"Found day '{text}' in row {row_idx}, column {col_idx}")
                days[row_idx] = text
                current_day = text
    
    # Now process each row, trying to extract time, course, venue, and invigilators
    for row_idx in range(1, num_rows):  # Skip header row
        row = main_table.rows[row_idx]
        
        # Skip rows with fewer than 2 cells (not enough data)
        if len(row.cells) < 2:
            continue
            
        # Find day, time, course, venue and invigilators in this row
        day_value = None
        time_value = None
        venue_value = None
        course_value = None
        invigilator_values = []
        
        # If we already identified this row as containing a day, use it
        if row_idx in days:
            day_value = days[row_idx]
            logger.info(f"Using day from days dictionary: {day_value}")
        
        # Get all cell texts for this row
        cells_text = [cell.text.strip() for cell in row.cells]
        
        # Try to use header indices to find values
        if header_indices:
            if "day" in header_indices and header_indices["day"] < len(cells_text):
                if contains_day_name(cells_text[header_indices["day"]]):
                    day_value = cells_text[header_indices["day"]]
                    logger.info(f"Found day '{day_value}' using header index")
            
            if "time" in header_indices and header_indices["time"] < len(cells_text):
                time_text = cells_text[header_indices["time"]]
                extracted_time = extract_time(time_text)
                if extracted_time:
                    time_value = extracted_time
                    current_time = time_value
                    logger.info(f"Found time '{time_value}' using header index")
            
            if "course" in header_indices and header_indices["course"] < len(cells_text):
                course_text = cells_text[header_indices["course"]]
                extracted_course = extract_course_code(course_text)
                if extracted_course:
                    course_value = extracted_course
                    logger.info(f"Found course '{course_value}' using header index")
            
            if "venue" in header_indices and header_indices["venue"] < len(cells_text):
                venue_text = cells_text[header_indices["venue"]]
                extracted_venue = extract_venue(venue_text)
                if extracted_venue:
                    venue_value = extracted_venue
                    logger.info(f"Found venue '{venue_value}' using header index")
            
            if "invigilators" in header_indices and header_indices["invigilators"] < len(cells_text):
                invigilator_text = cells_text[header_indices["invigilators"]]
                extracted_invigilators = extract_invigilators(invigilator_text)
                if extracted_invigilators:
                    invigilator_values = extracted_invigilators
                    logger.info(f"Found invigilators '{', '.join(invigilator_values)}' using header index")
        
        # If we didn't find using header indices, try to identify in any cell
        # Try to identify time (format: HH:MM-HH:MM)
        if not time_value:
            for idx, text in enumerate(cells_text):
                extracted_time = extract_time(text)
                if extracted_time:
                    time_value = extracted_time
                    current_time = time_value
                    logger.info(f"Found time '{time_value}' in row {row_idx}, column {idx}")
                    break
        
        # Try to identify course
        if not course_value:
            for idx, text in enumerate(cells_text):
                extracted_course = extract_course_code(text)
                if extracted_course:
                    course_value = extracted_course
                    logger.info(f"Found course '{course_value}' in row {row_idx}, column {idx}")
                    break
        
        # Try to identify venue
        if not venue_value:
            for idx, text in enumerate(cells_text):
                extracted_venue = extract_venue(text)
                if extracted_venue:
                    venue_value = extracted_venue
                    logger.info(f"Found venue '{venue_value}' in row {row_idx}, column {idx}")
                    break
        
        # Try to identify invigilators
        if not invigilator_values:
            for idx, text in enumerate(cells_text):
                extracted_invigilators = extract_invigilators(text)
                if extracted_invigilators:
                    invigilator_values = extracted_invigilators
                    logger.info(f"Found invigilators '{', '.join(invigilator_values)}' in row {row_idx}, column {idx}")
                    break
        
        # If we still don't have a day but have found a day previously, use the most recent
        if day_value is None and current_day is not None:
            day_value = current_day
            logger.info(f"Using current day: {day_value}")
        
        # Process each cell for possible course information
        courses_found = []
        for idx, cell_text in enumerate(cells_text):
            cell_courses = process_cell_content(cell_text, time_value)
            if cell_courses:
                courses_found.extend(cell_courses)
                logger.info(f"Found courses in cell {idx}: {cell_courses}")
        
        # Create entries for each course found
        for course, course_time in courses_found:
            # Use course_time if available, otherwise use row time_value
            final_time = course_time or time_value
            
            # If we have day and either time or course information, create an entry
            if day_value and final_time and course:
                entry = ExamEntry(
                    day_value, 
                    final_time, 
                    course, 
                    venue_value or "", 
                    invigilator_values
                )
                
                # Use a unique key that includes venue
                unique_key = entry.get_unique_key()
                
                if unique_key not in unique_entries:
                    entries.append(entry)  # Add to entries list for time references
                    unique_entries[unique_key] = entry
                    logger.info(f"Added unique exam entry: {entry}")
                else:
                    logger.info(f"Skipping duplicate exam entry: {unique_key}")
                    
        # If no courses were found through the enhanced processing, fall back to the original approach
        if not courses_found:
            # Try to identify course
            course_value = None
            for idx, text in enumerate(cells_text):
                extracted_course = extract_course_code(text)
                if extracted_course:
                    course_value = extracted_course
                    logger.info(f"Found course '{course_value}' in row {row_idx}, column {idx}")
                    break
                    
            # Use the previous time if missing but we have a course
            if not time_value and course_value and entries:
                # Look for the most recent time value
                for entry in reversed(entries):
                    if entry.time:
                        time_value = entry.time
                        logger.info(f"Using previously found time: {time_value}")
                        break
            
            # Only add if we have both time and course
            if time_value and course_value:
                entry = ExamEntry(
                    day_value, 
                    time_value, 
                    course_value, 
                    venue_value or "", 
                    invigilator_values
                )
                
                # Use a unique key that includes venue
                unique_key = entry.get_unique_key()
                
                if unique_key not in unique_entries:
                    entries.append(entry)  # Add to entries list for time references
                    unique_entries[unique_key] = entry
                    logger.info(f"Added unique exam entry: {entry}")
                else:
                    logger.info(f"Skipping duplicate exam entry: {unique_key}")
    
    unique_entries_list = list(unique_entries.values())
    logger.info(f"Extracted {len(unique_entries_list)} unique exam entries")
    return unique_entries_list

def extract_exam_entries_from_table(table) -> List[ExamEntry]:
    """
    Extract exam entries from a table, handling merged cells for day, time, and course.
    """
    entries = []
    current_day, current_time, current_course = "", "", ""

    for i, row in enumerate(table.rows):
        # Skip header row
        if i == 0:
            continue

        cells = row.cells
        
        # Day (col 0), Time (col 1), Course (col 2), Venue (col 3)
        day_text = cells[0].text.strip()
        time_text = cells[1].text.strip()
        course_text = cells[2].text.strip()
        venue_text = cells[3].text.strip()

        # Handle merged cells by carrying forward the last seen value
        if day_text:
            current_day = day_text
        if time_text:
            current_time = time_text
        if course_text:
            current_course = course_text
        
        # If there's a venue, create an exam entry
        if venue_text:
            # Use carried-forward values for day, time, and course
            entry = ExamEntry(
                day=current_day,
                time=current_time,
                course=current_course,
                venue=venue_text
            )
            entries.append(entry)

    return entries

def process_docx_file(file_path: str) -> List[ExamEntry]:
    """
    Process a DOCX file to extract exam entries from the first table found.
    """
    try:
        doc = docx.Document(file_path)
        if not doc.tables:
            logger.error("No tables found in the document")
            raise ValueError("No tables found in the document")

        table = doc.tables[0]
        logger.info(f"Processing table with {len(table.rows)} rows and {len(table.columns)} columns")
        
        # Extract entries using the new function that handles merged cells
        exam_entries = extract_exam_entries_from_table(table)
        
        if not exam_entries:
            logger.warning("No exam entries extracted. The table might be empty or in an unexpected format.")
            return []
            
        logger.info(f"Successfully extracted {len(exam_entries)} exam entries")
        
        # Sort entries by date and time for chronological processing
        return sort_entries_by_date_and_time(exam_entries)

    except Exception as e:
        logger.exception(f"Error processing DOCX file at {file_path}")
        raise

def extract_day(text):
    """Extract day name with date from text"""
    # Match patterns like "Monday 15/07/2024" or "Friday 05/07/2024"
    match = re.search(r'([A-Za-z]+day\s+\d{1,2}/\d{1,2}/\d{4})', text)
    if match:
        return match.group(1)
    return None

def extract_date(day_string):
    """
    Extract date from a day string like "Friday 05/07/2024"
    Returns a tuple of (year, month, day) for sorting
    """
    # Extract the date part from the day string
    match = re.search(r'(\d{1,2})/(\d{1,2})/(\d{4})', day_string)
    if match:
        day, month, year = map(int, match.groups())
        return (year, month, day)
    return (9999, 12, 31)  # Default to a far future date if not found

def sort_entries_by_date_and_time(entries: List[ExamEntry]) -> List[ExamEntry]:
    """
    Sort exam entries by actual date and then time.
    """
    def get_sort_key(entry):
        # First by date (year, month, day)
        date_key = extract_date(entry.day)
        
        # Then by time
        time_key = 24 * 60  # Default to end of day
        if entry.time:
            try:
                # Extract the start time for sorting
                start_time = entry.time.split('-')[0].strip()
                hours, minutes = map(int, start_time.split(':'))
                time_key = hours * 60 + minutes
            except (ValueError, IndexError):
                pass
        
        return (date_key, time_key)
    
    # Sort entries based on extracted date and time
    return sorted(entries, key=get_sort_key) 