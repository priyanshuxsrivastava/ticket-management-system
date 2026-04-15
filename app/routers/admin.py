"""Admin-only routes for system-wide ticket management and statistics."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.dependencies import require_admin
from app.models.user import User
from app.models.ticket import TicketStatus, TicketPriority, TicketCategory
from app.schemas.ticket import PaginatedTicketResponse, AdminStatsResponse
from app.services import ticket_service

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get(
    "/tickets",
    response_model=PaginatedTicketResponse,
    summary="[Admin] List all tickets with advanced filters",
)
def admin_tickets(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
    status_filter: Optional[TicketStatus] = Query(None, alias="status"),
    priority: Optional[TicketPriority] = None,
    category: Optional[TicketCategory] = None,
    search: Optional[str] = Query(None, max_length=200),
    sort_by: Optional[str] = Query("created_at"),
    sort_order: Optional[str] = Query("desc"),
    page: int = Query(1, ge=1),
    per_page: int = Query(10, ge=1, le=100),
    assigned_to: Optional[int] = None,
    created_by: Optional[int] = None,
):
    return ticket_service.admin_list_tickets(
        db,
        ticket_status=status_filter, priority=priority, category=category,
        search=search, sort_by=sort_by, sort_order=sort_order,
        page=page, per_page=per_page,
        assigned_to=assigned_to, created_by=created_by,
    )


@router.get(
    "/stats",
    response_model=AdminStatsResponse,
    summary="[Admin] Dashboard statistics",
)
def admin_stats(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return ticket_service.admin_stats(db)