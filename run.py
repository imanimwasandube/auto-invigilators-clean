import uvicorn
from app.database.database import create_tables

if __name__ == "__main__":
    create_tables()
    # Using older uvicorn API that works with Python 3.6
    uvicorn.run(
        "app.main:app", 
        host="0.0.0.0", 
        port=9000, 
        reload=True,
        reload_excludes=["./uploads/*", "./results/*"]
    ) 