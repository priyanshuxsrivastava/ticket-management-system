"""SQLAlchemy Ticket model."""

import enum
from datetime import datetime, timezone

from sqlalchemy import (
    Column, Integer, String, Text, DateTime,
    Enum as SAEnum, ForeignKey,
)
from sqlalchemy.orm import relationship
from app.database import Base


class TicketStatus(str, enum.Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"


class TicketPriority(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TicketCategory(str, enum.Enum):
    BUG = "bug"
    FEATURE = "feature"
    SUPPORT = "support"
    ENHANCEMENT = "enhancement"
    OTHER = "other"


class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    status = Column(
        SAEnum(TicketStatus), default=TicketStatus.OPEN, nullable=False
    )
    priority = Column(
        SAEnum(TicketPriority), default=TicketPriority.MEDIUM, nullable=False
    )
    category = Column(
        SAEnum(TicketCategory), default=TicketCategory.OTHER, nullable=False
    )
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    assigned_to = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    creator = relationship(
        "User", foreign_keys=[created_by], backref="created_tickets"
    )
    assignee = relationship(
        "User", foreign_keys=[assigned_to], backref="assigned_tickets"
    )

    def __repr__(self):
        return (
            f"<Ticket(id={self.id}, title='{self.title}', "
            f"status='{self.status}', priority='{self.priority}')>"
        )