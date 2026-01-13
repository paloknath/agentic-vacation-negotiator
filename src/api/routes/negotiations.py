"""Negotiation API endpoints."""

import uuid
from datetime import datetime
from typing import Dict

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from src.agents.broker_agent import ExchangeBrokerAgent
from src.agents.traveler_agent import TravelerAgent
from src.models.messages import (
    CounterOffer,
    NegotiationConfirmation,
    NegotiationRequest,
    NegotiationResponse,
    TravelerPreferences,
)
from src.models.state import NegotiationState
from src.config import get_settings
from src.services.llm_service import get_llm_service

router = APIRouter()

# In-memory storage for negotiations (would use database in production)
negotiations_store: Dict[str, NegotiationState] = {}


class NaturalLanguageRequest(BaseModel):
    """Natural language negotiation request."""

    traveler_id: str
    request: str


class StartNegotiationRequest(BaseModel):
    """Request to start negotiation."""

    preferences: TravelerPreferences


@router.post("/negotiations/natural", response_model=NegotiationResponse)
async def start_negotiation_natural(
    request: NaturalLanguageRequest,
) -> NegotiationResponse:
    """Start negotiation from natural language request.

    Args:
        request: Natural language request

    Returns:
        Negotiation response
    """
    settings = get_settings()

    # Parse natural language using TravelerAgent
    traveler_agent = TravelerAgent(llm_enabled=settings.llm_enabled)
    if settings.llm_enabled:
        llm_service = get_llm_service()
        traveler_agent.set_llm_service(llm_service)

    preferences = await traveler_agent.parse_natural_language_request(request.request)
    preferences.traveler_id = request.traveler_id

    # Create negotiation
    return await _start_negotiation(preferences)


@router.post("/negotiations", response_model=NegotiationResponse)
async def start_negotiation(request: StartNegotiationRequest) -> NegotiationResponse:
    """Start a new negotiation.

    Args:
        request: Negotiation request with structured preferences

    Returns:
        Negotiation response
    """
    return await _start_negotiation(request.preferences)


async def _start_negotiation(preferences: TravelerPreferences) -> NegotiationResponse:
    """Internal function to start negotiation.

    Args:
        preferences: Traveler preferences

    Returns:
        Negotiation response
    """
    settings = get_settings()

    # Create negotiation state
    negotiation_id = str(uuid.uuid4())
    state = NegotiationState(
        negotiation_id=negotiation_id,
        traveler_id=preferences.traveler_id,
        original_preferences=preferences,
        current_preferences=preferences,
        max_rounds=settings.max_negotiation_rounds,
        llm_enabled=settings.llm_enabled,
    )

    # Initialize broker agent
    broker = ExchangeBrokerAgent(llm_enabled=settings.llm_enabled)

    # Start negotiation
    result = await broker.start_negotiation(state)

    # Store state (in production, would save to database)
    if result.status.value != "failed":
        # Store the state for later retrieval
        # Note: start_negotiation already called process internally
        negotiations_store[negotiation_id] = state

    # Build response
    return NegotiationResponse(
        negotiation_id=negotiation_id,
        status=result.status,
        current_round=1,
        max_rounds=settings.max_negotiation_rounds,
        offers=result.ranked_offers,
        reasoning=result.explanation,
        next_actions=["review_offers", "submit_counter", "confirm_selection"],
        metadata=result.metadata if hasattr(result, "metadata") else {},
    )


@router.get("/negotiations/{negotiation_id}", response_model=NegotiationResponse)
async def get_negotiation(negotiation_id: str) -> NegotiationResponse:
    """Get negotiation status.

    Args:
        negotiation_id: Negotiation ID

    Returns:
        Negotiation response

    Raises:
        HTTPException: If negotiation not found
    """
    if negotiation_id not in negotiations_store:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Negotiation {negotiation_id} not found",
        )

    state = negotiations_store[negotiation_id]

    return NegotiationResponse(
        negotiation_id=negotiation_id,
        status=state.status,
        current_round=state.current_round,
        max_rounds=state.max_rounds,
        offers=state.ranked_offers,
        reasoning=state.current_explanation,
        next_actions=_get_next_actions(state),
        metadata=state.metadata,
    )


@router.post("/negotiations/{negotiation_id}/counter", response_model=NegotiationResponse)
async def submit_counter_offer(
    negotiation_id: str, counter: CounterOffer
) -> NegotiationResponse:
    """Submit a counter-offer.

    Args:
        negotiation_id: Negotiation ID
        counter: Counter-offer

    Returns:
        Updated negotiation response

    Raises:
        HTTPException: If negotiation not found
    """
    if negotiation_id not in negotiations_store:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Negotiation {negotiation_id} not found",
        )

    state = negotiations_store[negotiation_id]

    # Add counter-offer to state
    state.counter_offers.append(counter)
    state.rejected_offer_ids.extend(counter.rejected_offer_ids)

    # Update preferences if provided
    if counter.adjusted_preferences:
        state.current_preferences = counter.adjusted_preferences

    # Continue negotiation
    settings = get_settings()
    broker = ExchangeBrokerAgent(llm_enabled=settings.llm_enabled)

    result = await broker.handle_counter_offer(state)

    # Update stored state
    negotiations_store[negotiation_id] = state

    return NegotiationResponse(
        negotiation_id=negotiation_id,
        status=result.status,
        current_round=state.current_round,
        max_rounds=state.max_rounds,
        offers=result.ranked_offers,
        reasoning=result.explanation,
        next_actions=_get_next_actions(state),
        metadata=result.metadata if hasattr(result, "metadata") else {},
    )


@router.post("/negotiations/{negotiation_id}/confirm")
async def confirm_selection(
    negotiation_id: str, confirmation: NegotiationConfirmation
) -> Dict:
    """Confirm offer selection and create booking.

    Args:
        negotiation_id: Negotiation ID
        confirmation: Confirmation details

    Returns:
        Booking confirmation

    Raises:
        HTTPException: If negotiation not found or offer not found
    """
    if negotiation_id not in negotiations_store:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Negotiation {negotiation_id} not found",
        )

    state = negotiations_store[negotiation_id]

    # Find selected offer
    selected_offer = None
    for ranked_offer in state.ranked_offers:
        if ranked_offer.offer.offer_id == confirmation.selected_offer_id:
            selected_offer = ranked_offer.offer
            break

    if not selected_offer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Offer {confirmation.selected_offer_id} not found",
        )

    # In production, would call RCI booking API
    booking_id = str(uuid.uuid4())
    confirmation_number = f"RCI{uuid.uuid4().hex[:8].upper()}"

    # Update state
    state.selected_offer = selected_offer
    state.status = "settled"

    return {
        "booking_id": booking_id,
        "confirmation_number": confirmation_number,
        "status": "confirmed",
        "resort": selected_offer.resort.name,
        "check_in": str(selected_offer.check_in_date),
        "check_out": str(selected_offer.check_out_date),
        "total_cost": selected_offer.total_cost,
        "message": "Booking confirmed! You will receive a confirmation email shortly.",
    }


@router.get("/negotiations/{negotiation_id}/explanation")
async def get_explanation(negotiation_id: str) -> Dict:
    """Get detailed explanation for negotiation.

    Args:
        negotiation_id: Negotiation ID

    Returns:
        Explanation details

    Raises:
        HTTPException: If negotiation not found
    """
    if negotiation_id not in negotiations_store:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Negotiation {negotiation_id} not found",
        )

    state = negotiations_store[negotiation_id]

    return {
        "negotiation_id": negotiation_id,
        "explanation": state.current_explanation,
        "reasoning_traces": [
            {
                "agent": trace.agent_name,
                "decision_point": trace.decision_point,
                "reasoning": trace.reasoning,
                "llm_used": trace.llm_used,
            }
            for trace in state.reasoning_traces
        ],
        "utility_scores": [
            {
                "offer_id": ranked.offer.offer_id,
                "resort": ranked.offer.resort.name,
                "total_score": ranked.utility_score.total_score,
                "breakdown": ranked.utility_score.component_scores,
            }
            for ranked in state.ranked_offers[:5]
        ],
    }


def _get_next_actions(state: NegotiationState) -> list:
    """Get next available actions.

    Args:
        state: Negotiation state

    Returns:
        List of next actions
    """
    if state.status == "awaiting_traveler":
        return ["review_offers", "submit_counter", "confirm_selection"]
    elif state.status == "confirmed":
        return ["confirm_selection"]
    elif state.status == "settled":
        return []
    else:
        return ["review_offers"]
