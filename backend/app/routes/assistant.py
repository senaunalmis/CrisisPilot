from fastapi import APIRouter

from app.models.assistant import AssistantQuery, MessageRequest
from app.routes.ai_limit import LIMIT_AI_USE
from app.services.assistant_service import answer, understand

router = APIRouter()


@router.post("/assistant/messages", dependencies=[LIMIT_AI_USE])
def send_message(request: MessageRequest):
    return answer(understand(request.message, request.previous))


@router.post("/assistant/queries")
def run_query(query: AssistantQuery):
    """Answers a query again after the person picked a port. The AI model is not used."""
    return answer(query)
