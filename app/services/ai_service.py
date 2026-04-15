"""
AI Ticket Assistant — retrieval-based natural language query handler.

Parses user queries using pattern matching, retrieves data from the database,
and returns human-readable responses. No external AI API required.
"""

import re
from typing import Optional, List, Tuple

from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.models.ticket import Ticket, TicketStatus, TicketPriority
from app.models.user import User, UserRole
from app.schemas.ticket import TicketResponse, AIQueryResponse
from app.utils.logger import get_logger

logger = get_logger(__name__)


# ───────── Intent Detection ─────────

INTENTS = [
    ("ticket_status",    r"(?:what(?:'s| is))?\s*(?:the\s+)?status\s+(?:of\s+)?ticket\s*#?(\d+)"),
    ("ticket_summary",   r"(?:summarize|summary|details?\s+(?:of|for))\s+ticket\s*#?(\d+)"),
    ("get_ticket",       r"(?:show|get|fetch|display)\s+ticket\s*#?(\d+)"),
    ("high_priority",    r"(?:show|list|get|find|display)?\s*(?:all\s+)?(?:high|critical)\s+priority\s+(?:open\s+)?tickets"),
    ("open_tickets",     r"(?:show|list|get|find|display)?\s*(?:all\s+)?open\s+tickets"),
    ("tickets_by_user",  r"(?:which\s+)?tickets\s+(?:were\s+)?(?:created|made|opened)\s+by\s+(?:user\s+)?['\"]?(\w+)['\"]?"),
    ("count_tickets",    r"how\s+many\s+tickets"),
    ("overdue_critical", r"(?:critical|urgent)\s+(?:open\s+)?tickets"),
    ("search_tickets",   r"(?:search|find)\s+tickets?\s+(?:about|containing|with|for)\s+['\"]?(.+?)['\"]?\s*$"),
    ("help",             r"(?:help|what can you do|commands)"),
]


def _detect_intent(query: str) -> Tuple[str, Optional[str]]:
    """Return (intent_name, captured_group_or_None)."""
    q = query.strip().lower()
    for intent_name, pattern in INTENTS:
        match = re.search(pattern, q, re.IGNORECASE)
        if match:
            group = match.group(1) if match.lastindex and match.lastindex >= 1 else None
            return intent_name, group
    return "unknown", None


# ───────── Response Builders ─────────

def _fmt_ticket(t: Ticket) -> str:
    return (
        f"  • Ticket #{t.id}: \"{t.title}\" | Status: {t.status.value} "
        f"| Priority: {t.priority.value} | Category: {t.category.value}"
    )


def _ticket_list_response(tickets: List[Ticket], label: str) -> Tuple[str, List[TicketResponse]]:
    if not tickets:
        return f"No {label} found.", []
    lines = [f"Found {len(tickets)} {label}:\n"] + [_fmt_ticket(t) for t in tickets]
    return "\n".join(lines), [TicketResponse.model_validate(t) for t in tickets]


# ───────── Main Handler ─────────

def handle_ai_query(db: Session, query: str, user: User) -> AIQueryResponse:
    intent, param = _detect_intent(query)
    logger.info("AI query: intent=%s, param=%s, user=%s", intent, param, user.username)

    is_admin = user.role == UserRole.ADMIN

    # ── ticket_status ──
    if intent == "ticket_status":
        ticket = db.query(Ticket).filter(Ticket.id == int(param)).first()
        if not ticket:
            return AIQueryResponse(query=query, intent=intent, response=f"Ticket #{param} not found.")
        if not is_admin and ticket.created_by != user.id:
            return AIQueryResponse(query=query, intent=intent, response="Access denied for this ticket.")
        return AIQueryResponse(
            query=query, intent=intent,
            response=f"Ticket #{ticket.id} (\"{ticket.title}\") is currently **{ticket.status.value}**.",
            tickets=[TicketResponse.model_validate(ticket)],
        )

    # ── ticket_summary / get_ticket ──
    if intent in ("ticket_summary", "get_ticket"):
        ticket = db.query(Ticket).filter(Ticket.id == int(param)).first()
        if not ticket:
            return AIQueryResponse(query=query, intent=intent, response=f"Ticket #{param} not found.")
        if not is_admin and ticket.created_by != user.id:
            return AIQueryResponse(query=query, intent=intent, response="Access denied for this ticket.")
        summary = (
            f"📋 **Ticket #{ticket.id} Summary**\n"
            f"  Title:       {ticket.title}\n"
            f"  Description: {ticket.description}\n"
            f"  Status:      {ticket.status.value}\n"
            f"  Priority:    {ticket.priority.value}\n"
            f"  Category:    {ticket.category.value}\n"
            f"  Created by:  User #{ticket.created_by}\n"
            f"  Assigned to: {'User #' + str(ticket.assigned_to) if ticket.assigned_to else 'Unassigned'}\n"
            f"  Created at:  {ticket.created_at}\n"
            f"  Updated at:  {ticket.updated_at}"
        )
        return AIQueryResponse(
            query=query, intent=intent, response=summary,
            tickets=[TicketResponse.model_validate(ticket)],
        )

    # ── high_priority / overdue_critical ──
    if intent in ("high_priority", "overdue_critical"):
        q = db.query(Ticket).filter(
            Ticket.priority.in_([TicketPriority.HIGH, TicketPriority.CRITICAL]),
            Ticket.status.in_([TicketStatus.OPEN, TicketStatus.IN_PROGRESS]),
        )
        if not is_admin:
            q = q.filter(Ticket.created_by == user.id)
        tickets = q.all()
        text, ticket_list = _ticket_list_response(tickets, "high/critical priority open tickets")
        return AIQueryResponse(query=query, intent=intent, response=text, tickets=ticket_list)

    # ── open_tickets ──
    if intent == "open_tickets":
        q = db.query(Ticket).filter(Ticket.status == TicketStatus.OPEN)
        if not is_admin:
            q = q.filter(Ticket.created_by == user.id)
        tickets = q.all()
        text, ticket_list = _ticket_list_response(tickets, "open tickets")
        return AIQueryResponse(query=query, intent=intent, response=text, tickets=ticket_list)

    # ── tickets_by_user ──
    if intent == "tickets_by_user":
        target_user = db.query(User).filter(User.username == param.lower()).first()
        if not target_user:
            return AIQueryResponse(query=query, intent=intent, response=f"User '{param}' not found.")
        if not is_admin and target_user.id != user.id:
            return AIQueryResponse(query=query, intent=intent, response="Access denied.")
        tickets = db.query(Ticket).filter(Ticket.created_by == target_user.id).all()
        text, ticket_list = _ticket_list_response(tickets, f"tickets created by {param}")
        return AIQueryResponse(query=query, intent=intent, response=text, tickets=ticket_list)

    # ── count_tickets ──
    if intent == "count_tickets":
        q = db.query(Ticket)
        if not is_admin:
            q = q.filter(Ticket.created_by == user.id)
        count = q.count()
        scope = "in the system" if is_admin else "that you created"
        return AIQueryResponse(
            query=query, intent=intent,
            response=f"There are **{count}** tickets {scope}.",
        )

    # ── search_tickets ──
    if intent == "search_tickets" and param:
        pattern = f"%{param}%"
        q = db.query(Ticket).filter(
            or_(Ticket.title.ilike(pattern), Ticket.description.ilike(pattern))
        )
        if not is_admin:
            q = q.filter(Ticket.created_by == user.id)
        tickets = q.all()
        text, ticket_list = _ticket_list_response(tickets, f"tickets matching '{param}'")
        return AIQueryResponse(query=query, intent=intent, response=text, tickets=ticket_list)

    # ── help ──
    if intent == "help":
        return AIQueryResponse(
            query=query, intent=intent,
            response=(
                "🤖 **AI Ticket Assistant — Supported Queries:**\n"
                "  • What is the status of ticket 12?\n"
                "  • Summarize ticket 5\n"
                "  • Show ticket 3\n"
                "  • Show all high priority open tickets\n"
                "  • Show all open tickets\n"
                "  • Which tickets were created by john_doe?\n"
                "  • How many tickets?\n"
                "  • Search tickets about login\n"
                "  • Help"
            ),
        )

    # ── unknown ──
    return AIQueryResponse(
        query=query, intent="unknown",
        response=(
            "I'm sorry, I didn't understand that query. "
            "Try asking something like 'What is the status of ticket 12?' "
            "or type 'help' to see what I can do."
        ),
    )