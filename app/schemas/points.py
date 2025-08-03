from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.models.points import PointsPurpose


class PointsUsageBase(BaseModel):
    """
    Base points usage schema with shared properties
    """
    purpose: PointsPurpose
    credited: int = 0
    debited: int = 0
    description: Optional[str] = None


class PointsUsageCreate(PointsUsageBase):
    """
    Points usage creation schema
    """
    user_id: int
    balance: int


class PointsUsage(PointsUsageBase):
    """
    Points usage response schema
    """
    id: int
    user_id: int
    balance: int
    timestamp: datetime

    class Config:
        from_attributes = True


class PointsBalance(BaseModel):
    """
    Points balance response schema
    """
    user_id: int
    points: int
    username: str