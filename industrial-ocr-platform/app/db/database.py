from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# We will use a local SQLite file named "industrial_ocr.db"
SQLALCHEMY_DATABASE_URL = "sqlite:///./industrial_ocr.db"

# Create the database engine
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)

# Create a session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# This is the base class our database tables will inherit from
Base = declarative_base()

def get_db():
    """Dependency to get the database session for FastAPI."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()