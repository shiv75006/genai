from datetime import datetime
from enum import Enum
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum as SQLAlchemyEnum
from sqlalchemy.orm import relationship

from app.db.database import Base


class PointsPurpose(str, Enum):
    REGISTRATION = "registration"
    PAPER_UPLOAD = "paper_upload"
    PAPER_DOWNLOAD = "paper_download"
    CHAT_MESSAGE = "chat_message"
    ADMIN_CREDIT = "admin_credit"


class PointsUsage(Base):
    __tablename__ = "points_usage"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    purpose = Column(SQLAlchemyEnum(PointsPurpose), nullable=False)
    credited = Column(Integer, default=0, nullable=False)
    debited = Column(Integer, default=0, nullable=False)
    balance = Column(Integer, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    description = Column(String, nullable=True)

    # Relationships
    user = relationship("User", back_populates="points_usage")

    def __repr__(self):
        return f"<PointsUsage {self.purpose} for user {self.user_id}>"