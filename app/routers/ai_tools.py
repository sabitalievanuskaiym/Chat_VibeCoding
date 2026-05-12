"""Simulated translation + quick reply suggestions."""

from fastapi import APIRouter

from app.ai_service import quick_replies_from_last, simulate_translate
from app.schemas import QuickRepliesRequest, QuickRepliesResponse, TranslateRequest, TranslateResponse

router = APIRouter(prefix="/api/ai", tags=["ai"])


@router.post("/translate", response_model=TranslateResponse)
def translate(payload: TranslateRequest):
    return TranslateResponse(translated=simulate_translate(payload.text, payload.target), target=payload.target)


@router.post("/quick-replies", response_model=QuickRepliesResponse)
def quick_replies(payload: QuickRepliesRequest):
    return QuickRepliesResponse(suggestions=quick_replies_from_last(payload.last_message))
