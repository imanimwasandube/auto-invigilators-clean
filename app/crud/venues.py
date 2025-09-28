from app.database.database import get_db_connection

def create_venue(name: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('INSERT INTO venues (name) VALUES (?)', (name,))
    conn.commit()
    conn.close()

def get_venues():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM venues')
    venues = cursor.fetchall()
    conn.close()
    return venues

def get_venue(venue_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM venues WHERE id = ?', (venue_id,))
    venue = cursor.fetchone()
    conn.close()
    return venue

def update_venue(venue_id: int, name: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE venues SET name = ? WHERE id = ?', (name, venue_id))
    conn.commit()
    conn.close()

def delete_venue(venue_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM venues WHERE id = ?', (venue_id,))
    conn.commit()
    conn.close() 