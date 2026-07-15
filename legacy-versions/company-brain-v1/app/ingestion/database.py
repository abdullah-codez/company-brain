from sqlmodel import SQLModel, create_engine, Session

# PostgreSQL connection string matching your docker-compose.yml
# Format: postgresql://user:password@host:port/database_name
postgres_url = "postgresql://admin:adminpassword@localhost:5432/companybrain"

# Echo=False keeps the terminal clean. Set to True if you want to see the raw SQL queries.
engine = create_engine(postgres_url, echo=False)

def create_db_and_tables():
    """Creates the database and the tables based on models.py"""
    SQLModel.metadata.create_all(engine)

def get_session():
    """Yields a database session for our loader script to use"""
    with Session(engine) as session:
        yield session