"""AI Ticket Assistant route — natural-language ticket queries."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.ticket import AIQueryRequest, AIQueryResponse
from app.services.ai_service import handle_ai_query

router = APIRouter(prefix="/ai", tags=["AI Ticket Assistant"])


@router.post(
    "/ask",
    response_model=AIQueryResponse,
    summary="Ask the AI assistant about tickets",
)
def ask_ai(
    payload: AIQueryRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Send a natural-language query about your tickets.

    **Example queries:**
    - What is the status of ticket 12?
    - Summarize ticket 5
    - Show all high priority open tickets
    - Which tickets were created by john_doe?
    - How many tickets?
    - Search tickets about login bug
    - Help
    """
    return handle_ai_query(db, payload.query, user)