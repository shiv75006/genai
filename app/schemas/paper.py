from datetime import datetime
from typing import Optional, List, Any

from pydantic import BaseModel, Field


# Shared properties
class PaperBase(BaseModel):
    """
    Base paper schema with shared properties
    """
    title: str
    author: str
    description: Optional[str] = None
    tags: List[str] = []


# Properties to receive via API on creation
class PaperCreate(PaperBase):
    """
    Paper creation schema
    """
    pass


# Properties to return via API
class Paper(PaperBase):
    """
    Paper response schema
    """
    id: int
    upload_date: datetime
    filename: str
    user_id: int

    class Config:
        from_attributes = True


# Paper with similarity score
class PaperWithSimilarity(Paper):
    """
    Paper response schema with similarity score
    """
    similarity: float


# Chat message
class ChatMessage(BaseModel):
    """
    Chat message schema
    """
    question: str


# Chat response
class ChatResponse(BaseModel):
    """
    Chat response schema
    """
    answer: str
    sources: List[str] = []
    points_used: int = 2
    remaining_points: int