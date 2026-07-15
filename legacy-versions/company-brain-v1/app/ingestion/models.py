from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import datetime, timezone

class RawDocument(SQLModel, table=True):
    __tablename__ = "raw_documents"

    id: str = Field(default=None, primary_key=True)
    file_path: str = Field(unique=True, index=True)
    category: str = Field(index=True)
    
    # --- NEW FIELDS FOR FRONTMATTER ---
    title: Optional[str] = None
    description: Optional[str] = None
    # ----------------------------------
    
    content: str 
    source_url: str
    status: str = Field(default="pending") 
    last_updated: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))