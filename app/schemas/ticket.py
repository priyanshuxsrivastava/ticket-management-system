"""Pydantic schemas for Ticket-related request/response validation."""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field

from app.models.ticket import TicketStatus, TicketPriority, TicketCategory


# --------------- Request Schemas ---------------

class TicketCreate(BaseModel):
    title: str = Field(
        ..., min_length=3, max_length=200,
        examples=["Login page not loading"],
    )
    description: str = Field(
        ..., min_length=10, max_length=5000,
        examples=["The login page returns a 500 error when accessed."],
    )
    priority: Optional[TicketPriority] = Field(
        TicketPriority.MEDIUM, examples=["high"]
    )
    category: Optional[TicketCategory] = Field(
        TicketCategory.OTHER, examples=["bug"]
    )
    assigned_to: Optional[int] = Field(None, examples=[2])


class TicketUpdate(BaseModel):
    title: Optional[str] = Field(
        None, min_length=3, max_length=200
    )
    description: Optional[str] = Field(
        None, min_length=10, max_length=5000
    )
    priority: Optional[TicketPriority] = None
    category: Optional[TicketCategory] = None
    assigned_to: Optional[int] = None


class TicketStatusUpdate(BaseModel):
    status: TicketStatus = Field(..., examples=["in_progress"])


class TicketFilter(BaseModel):
    status: Optional[TicketStatus] = None
    priority: Optional[TicketPriority] = None
    category: Optional[TicketCategory] = None
    search: Optional[str] = Field(None, max_length=200)
    sort_by: Optional[str] = Field("created_at", pattern="^(created_at|updated_at|priority|status|title)$")
    sort_order: Optional[str] = Field("desc", pattern="^(asc|desc)$")
    page: Optional[int] = Field(1, ge=1)
    per_page: Optional[int] = Field(10, ge=1, le=100)


# --------------- Response Schemas ---------------

class TicketResponse(BaseModel):
    id: int
    title: str
    description: str
    status: str
    priority: str
    category: str
    created_by: int
    assigned_to: Optional[int]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PaginatedTicketResponse(BaseModel):
    tickets: List[TicketResponse]
    total: int
    page: int
    per_page: int
    total_pages: int


class AdminStatsResponse(BaseModel):
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    resolved_tickets: int
    closed_tickets: int
    low_priority: int
    medium_priority: int
    high_priority: int
    critical_priority: int
    tickets_by_category: dict
    total_users: int
    recent_tickets: List[TicketResponse]


# --------------- AI Assistant Schemas ---------------

class AIQueryRequest(BaseModel):
    query: str = Field(
        ..., min_length=3, max_length=500,
        examples=["What is the status of ticket 12?"],
    )


class AIQueryResponse(BaseModel):
    query: str
    intent: str
    response: str
    tickets: Optional[List[TicketResponse]] = None