import os
from pathlib import Path
from sqlmodel import SQLModel, create_engine # or from sqlalchemy import create_engine

# 1. Define a writable directory in the user's home folder
app_dir = Path.home() / ".eztest" 
app_dir.mkdir(parents=True, exist_ok=True) # Creates the folder if it doesn't exist

# 2. Set the absolute path for the SQLite file
db_path = app_dir / "database.db"
sqlite_url = f"sqlite:///{db_path}"

# 3. Create the engine
engine = create_engine(sqlite_url, connect_args={"check_same_thread": False})

def create_db_and_tables():
    SQLModel.metadata.create_all(engine)
