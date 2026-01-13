"""Simple database initialization script."""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Import models
import sys
sys.path.insert(0, "c:\\ALOK_LEARNING\\RCI Agent Negotiation")

from src.models.database import Base

# Create engine directly
DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/rci_negotiation"

def init_database():
    """Initialize database tables."""
    print("=" * 70)
    print("Database Initialization")
    print("=" * 70)
    print()

    # Create engine
    engine = create_engine(DATABASE_URL, echo=False)

    # Test connection
    print("Checking database connection...")
    try:
        from sqlalchemy import text
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print("[OK] Database connection successful")
        print()
    except Exception as e:
        print(f"[ERROR] Database connection failed: {e}")
        return False

    # Create tables
    print("Creating tables...")
    try:
        Base.metadata.create_all(bind=engine)
        print("[OK] All tables created successfully")
        
        # List created tables
        print()
        print("Created tables:")
        for table_name in Base.metadata.tables.keys():
            print(f"  - {table_name}")
        
        print()
        print("=" * 70)
        print("Database initialization complete!")
        print("=" * 70)
        return True

    except Exception as e:
        print(f"[ERROR] Failed to create tables: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = init_database()
    exit(0 if success else 1)
