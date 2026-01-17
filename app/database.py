"""
Database setup: engine, session, and Base.
"""
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Define the database URL (using SQLite, a single file)
DATABASE_URL = "sqlite:///./pc_builder.db"

# Create the SQLAlchemy engine
engine = create_engine(
    DATABASE_URL, 
    # required for SQLite
    connect_args={"check_same_thread": False} 
)

# Create a SessionLocal class, which will be our database session
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for our SQLAlchemy models
Base = declarative_base()

def get_db():
    """
    Dependency to get a DB session for each request.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()