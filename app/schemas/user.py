from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, EmailStr, Field

from app.models.user import UserRole


# Shared properties
class UserBase(BaseModel):
    """
    Base user schema with shared properties
    """
    username: Optional[str] = None
    email: Optional[EmailStr] = None


# Properties to receive via API on creation
class UserCreate(UserBase):
    """
    User creation schema
    """
    username: str
    email: EmailStr
    password: str


# Properties to receive via API on update
class UserUpdate(UserBase):
    """
    User update schema
    """
    password: Optional[str] = None


# Properties to return via API
class User(UserBase):
    """
    User response schema
    """
    id: int
    role: UserRole
    points: int
    created_at: datetime
    last_login: Optional[datetime] = None

    class Config:
        from_attributes = True


# Admin update user schema
class UserAdminUpdate(BaseModel):
    """
    Admin user update schema
    """
    role: Optional[UserRole] = None


# Add points schema
class AddPoints(BaseModel):
    """
    Add points schema
    """
    points: int = Field(..., gt=0)
    description: Optional[str] = None


# User with papers
class UserWithPapers(User):
    """
    User response schema with papers
    """
    papers: List["PaperBase"] = []

    class Config:
        from_attributes = True


# Import at the end to avoid circular imports
from app.schemas.paper import PaperBase
UserWithPapers.model_rebuild()