"""LangGraph state definitions for negotiation workflow."""

from typing import List, Optional

from pydantic import BaseModel, Field, ConfigDict

from src.models.messages import (
    CounterOffer,
    NegotiationStatus,
    Offer,
    RankedOffer,
    ReasoningTrace,
    TravelerPreferences,
)


class NegotiationState(BaseModel):
    """State for the negotiation workflow."""

    # Identifiers
    negotiation_id: str
    traveler_id: str

    # Status
    status: NegotiationStatus = NegotiationStatus.INITIATED
    current_round: int = 0
    max_rounds: int = 5

    # Preferences
    original_preferences: TravelerPreferences
    current_preferences: TravelerPreferences

    # RCI Data
    rci_available_resorts: List[dict] = Field(default_factory=list)
    rci_pricing_data: dict = Field(default_factory=dict)

    # Offers
    raw_offers: List[Offer] = Field(default_factory=list)
    all_offers: List[Offer] = Field(default_factory=list)  # All offers from all rounds
    ranked_offers: List[RankedOffer] = Field(default_factory=list)
    selected_offer: Optional[Offer] = None

    # Counter-offers
    counter_offers: List[CounterOffer] = Field(default_factory=list)
    rejected_offer_ids: List[str] = Field(default_factory=list)

    # Reasoning - Changed from Annotated to regular List
    reasoning_traces: List[ReasoningTrace] = Field(default_factory=list)
    current_explanation: Optional[str] = None

    # Convergence
    previous_best_score: Optional[float] = None
    utility_delta: Optional[float] = None
    converged: bool = False
    
    # Router State
    router_directive: Optional[str] = None
    router_decision: Optional[str] = None  # "refine", "ask_user", "finalize"
    refine_count: int = 0  # Track refine iterations separately

    # Metadata
    llm_enabled: bool = True
    error_message: Optional[str] = None
    metadata: dict = Field(default_factory=dict)
    
    model_config = ConfigDict(arbitrary_types_allowed=True)


class WorkflowOutput(BaseModel):
    """Output from the negotiation workflow."""

    negotiation_id: str
    status: NegotiationStatus
    ranked_offers: List[RankedOffer]
    explanation: Optional[str] = None
    converged: bool = False
    error: Optional[str] = None
    metadata: dict = Field(default_factory=dict)
