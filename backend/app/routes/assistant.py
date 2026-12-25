from fastapi import APIRouter

from app.models.assistant import AssistantQuery, MessageRequest
from app.services.assistant_service import answer, understand

router = APIRouter()


@router.post("/assistant/messages")
def send_message(request: MessageRequest):
    return answer(understand(request.message, request.previous))


@router.post("/assistant/queries")
def run_query(query: AssistantQuery):
    """Answers a query again after the person picked a port. The AI model is not used."""
    return answer(query)
