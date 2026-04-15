"""Business logic for ticket CRUD and admin operations."""

import math
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import asc, desc, func, or_
from fastapi import HTTPException, status

from app.models.ticket import Ticket, TicketStatus, TicketPriority, TicketCategory
from app.models.user import User, UserRole
from app.schemas.ticket import (
    TicketCreate, TicketUpdate, TicketStatusUpdate,
    TicketResponse, PaginatedTicketResponse, AdminStatsResponse,
)
from app.utils.logger import get_logger

logger = get_logger(__name__)


# --------------- Helpers ---------------

SORT_COLUMNS = {
    "created_at": Ticket.created_at,
    "updated_at": Ticket.updated_at,
    "priority": Ticket.priority,
    "status": Ticket.status,
    "title": Ticket.title,
}


def _apply_filters(query, *, ticket_status=None, priority=None, category=None, search=None):
    if ticket_status:
        query = query.filter(Ticket.status == ticket_status)
    if priority:
        query = query.filter(Ticket.priority == priority)
    if category:
        query = query.filter(Ticket.category == category)
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            or_(Ticket.title.ilike(pattern), Ticket.description.ilike(pattern))
        )
    return query


def _apply_sorting(query, sort_by: str = "created_at", sort_order: str = "desc"):
    column = SORT_COLUMNS.get(sort_by, Ticket.created_at)
    direction = desc if sort_order == "desc" else asc
    return query.order_by(direction(column))


def _paginate(query, page: int, per_page: int):
    total = query.count()
    total_pages = max(math.ceil(total / per_page), 1)
    items = query.offset((page - 1) * per_page).limit(per_page).all()
    return items, total, total_pages


# --------------- CRUD ---------------

def create_ticket(db: Session, payload: TicketCreate, user: User) -> TicketResponse:
    ticket = Ticket(
        title=payload.title,
        description=payload.description,
        priority=payload.priority or TicketPriority.MEDIUM,
        category=payload.category or TicketCategory.OTHER,
        assigned_to=payload.assigned_to,
        created_by=user.id,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    logger.info("Ticket #%d created by user %s", ticket.id, user.username)
    return TicketResponse.model_validate(ticket)


def list_tickets(
    db: Session,
    user: User,
    *,
    ticket_status=None, priority=None, category=None,
    search=None, sort_by="created_at", sort_order="desc",
    page=1, per_page=10,
) -> PaginatedTicketResponse:
    query = db.query(Ticket).filter(Ticket.created_by == user.id)
    query = _apply_filters(
        query, ticket_status=ticket_status, priority=priority,
        category=category, search=search,
    )
    query = _apply_sorting(query, sort_by, sort_order)
    items, total, total_pages = _paginate(query, page, per_page)

    return PaginatedTicketResponse(
        tickets=[TicketResponse.model_validate(t) for t in items],
        total=total,
        page=page,
        per_page=per_page,
        total_pages=total_pages,
    )


def get_ticket_by_id(db: Session, ticket_id: int, user: User) -> TicketResponse:
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    if user.role != UserRole.ADMIN and ticket.created_by != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Access denied")

    return TicketResponse.model_validate(ticket)


def update_ticket(
    db: Session, ticket_id: int, payload: TicketUpdate, user: User
) -> TicketResponse:
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    if user.role != UserRole.ADMIN and ticket.created_by != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Access denied")

    update_data = payload.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(ticket, key, value)

    ticket.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(ticket)
    logger.info("Ticket #%d updated by user %s", ticket.id, user.username)
    return TicketResponse.model_validate(ticket)


def update_ticket_status(
    db: Session, ticket_id: int, payload: TicketStatusUpdate, user: User
) -> TicketResponse:
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    if user.role != UserRole.ADMIN and ticket.created_by != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Access denied")

    ticket.status = payload.status
    ticket.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(ticket)
    logger.info(
        "Ticket #%d status changed to '%s' by %s",
        ticket.id, payload.status.value, user.username,
    )
    return TicketResponse.model_validate(ticket)


def delete_ticket(db: Session, ticket_id: int, user: User) -> dict:
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    if user.role != UserRole.ADMIN and ticket.created_by != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Access denied")

    db.delete(ticket)
    db.commit()
    logger.info("Ticket #%d deleted by user %s", ticket_id, user.username)
    return {"detail": f"Ticket #{ticket_id} deleted successfully"}


# --------------- Admin ---------------

def admin_list_tickets(
    db: Session,
    *,
    ticket_status=None, priority=None, category=None,
    search=None, sort_by="created_at", sort_order="desc",
    page=1, per_page=10, assigned_to=None, created_by=None,
) -> PaginatedTicketResponse:
    query = db.query(Ticket)
    query = _apply_filters(
        query, ticket_status=ticket_status, priority=priority,
        category=category, search=search,
    )
    if assigned_to is not None:
        query = query.filter(Ticket.assigned_to == assigned_to)
    if created_by is not None:
        query = query.filter(Ticket.created_by == created_by)

    query = _apply_sorting(query, sort_by, sort_order)
    items, total, total_pages = _paginate(query, page, per_page)

    return PaginatedTicketResponse(
        tickets=[TicketResponse.model_validate(t) for t in items],
        total=total,
        page=page,
        per_page=per_page,
        total_pages=total_pages,
    )


def admin_stats(db: Session) -> AdminStatsResponse:
    total = db.query(func.count(Ticket.id)).scalar()

    status_counts = {
        s.value: db.query(func.count(Ticket.id)).filter(Ticket.status == s).scalar()
        for s in TicketStatus
    }
    priority_counts = {
        p.value: db.query(func.count(Ticket.id)).filter(Ticket.priority == p).scalar()
        for p in TicketPriority
    }
    category_counts = {
        c.value: db.query(func.count(Ticket.id)).filter(Ticket.category == c).scalar()
        for c in TicketCategory
    }

    total_users = db.query(func.count(User.id)).scalar()

    recent = (
        db.query(Ticket)
        .order_by(desc(Ticket.created_at))
        .limit(5)
        .all()
    )

    return AdminStatsResponse(
        total_tickets=total,
        open_tickets=status_counts.get("open", 0),
        in_progress_tickets=status_counts.get("in_progress", 0),
        resolved_tickets=status_counts.get("resolved", 0),
        closed_tickets=status_counts.get("closed", 0),
        low_priority=priority_counts.get("low", 0),
        medium_priority=priority_counts.get("medium", 0),
        high_priority=priority_counts.get("high", 0),
        critical_priority=priority_counts.get("critical", 0),
        tickets_by_category=category_counts,
        total_users=total_users,
        recent_tickets=[TicketResponse.model_validate(t) for t in recent],
    )