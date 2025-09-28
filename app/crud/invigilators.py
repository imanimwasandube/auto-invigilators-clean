from app.database.database import get_db_connection

def create_invigilator(name: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('INSERT INTO invigilators (name) VALUES (?)', (name,))
    conn.commit()
    conn.close()

def get_invigilators():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM invigilators')
    invigilators = cursor.fetchall()
    conn.close()
    return invigilators

def get_invigilator(invigilator_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM invigilators WHERE id = ?', (invigilator_id,))
    invigilator = cursor.fetchone()
    conn.close()
    return invigilator

def update_invigilator(invigilator_id: int, name: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE invigilators SET name = ? WHERE id = ?', (name, invigilator_id))
    conn.commit()
    conn.close()

def delete_invigilator(invigilator_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM invigilators WHERE id = ?', (invigilator_id,))
    conn.commit()
    conn.close() 