"""Message schemas for agent communication."""

from datetime import date, datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class NegotiationStatus(str, Enum):
    """Negotiation status enumeration."""

    INITIATED = "initiated"
    QUERYING_RCI = "querying_rci"
    GENERATING_OFFERS = "generating_offers"
    EVALUATING_OFFERS = "evaluating_offers"
    AWAITING_TRAVELER = "awaiting_traveler"
    COUNTER_ROUND = "counter_round"
    CONFIRMED = "confirmed"
    SETTLED = "settled"
    FAILED = "failed"
    CANCELLED = "cancelled"


class SubstitutionType(str, Enum):
    """Types of substitutions that can be offered."""

    DATE_SHIFT = "date_shift"
    DESTINATION_SIMILAR = "destination_similar"
    UNIT_UPGRADE = "unit_upgrade"
    UNIT_DOWNGRADE = "unit_downgrade"
    POINTS_TO_CASH = "points_to_cash"
    CASH_TO_POINTS = "cash_to_points"
    PERK_BUNDLE = "perk_bundle"
    DURATION_CHANGE = "duration_change"
    DYNAMIC_PRICING = "dynamic_pricing"
    GUEST_CERT_WAIVER = "guest_cert_waiver"


class TravelerPreferences(BaseModel):
    """Traveler preferences extracted from request."""

    traveler_id: str
    destination: Optional[str] = None
    destination_flexible: bool = True
    check_in_date: Optional[date] = None
    check_out_date: Optional[date] = None
    date_flexibility_days: int = 7
    num_guests: int = 2
    unit_type: Optional[str] = None  # e.g., "1BR", "2BR", "Studio"
    amenities_preferred: List[str] = Field(default_factory=list)
    max_budget_points: Optional[int] = None
    max_budget_cash: Optional[float] = None
    vacation_type: Optional[str] = None  # e.g., "beach", "ski", "city"
    special_requests: Optional[str] = None
    raw_request: Optional[str] = None  # Original natural language request

    @field_validator("check_in_date", "check_out_date", mode="before")
    @classmethod
    def parse_dates(cls, v: Any) -> Optional[date]:
        """Parse date strings to date objects."""
        if v is None:
            return None
        if isinstance(v, date):
            return v
        if isinstance(v, str):
            return datetime.fromisoformat(v).date()
        return v


class ResortInfo(BaseModel):
    """Resort information from RCI."""

    resort_id: str
    name: str
    location: str
    country: str
    description: Optional[str] = None
    amenities: List[str] = Field(default_factory=list)
    unit_types: List[str] = Field(default_factory=list)
    rating: Optional[float] = None
    images: List[str] = Field(default_factory=list)


class Substitution(BaseModel):
    """A substitution applied to an offer."""

    substitution_type: SubstitutionType
    original_value: Any
    substituted_value: Any
    reason: str
    impact_score: float = 0.0  # Positive or negative impact on utility


class Offer(BaseModel):
    """An offer for a timeshare exchange."""

    offer_id: str
    resort: ResortInfo
    check_in_date: date
    check_out_date: date
    unit_type: str
    num_nights: int
    points_cost: Optional[int] = None
    cash_cost: Optional[float] = None
    exchange_fee: Optional[float] = None
    total_cost: str
    availability_confirmed: bool = False
    substitutions: List[Substitution] = Field(default_factory=list)
    perks: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @property
    def has_substitutions(self) -> bool:
        """Check if offer has any substitutions."""
        return len(self.substitutions) > 0


class UtilityScore(BaseModel):
    """Utility score for an offer."""

    offer_id: str
    total_score: float
    component_scores: Dict[str, float] = Field(default_factory=dict)
    penalties: Dict[str, float] = Field(default_factory=dict)
    bonuses: Dict[str, float] = Field(default_factory=dict)
    explanation: Optional[str] = None


class RankedOffer(BaseModel):
    """An offer with its utility score and ranking."""

    rank: int
    offer: Offer
    utility_score: UtilityScore


class ReasoningTrace(BaseModel):
    """Reasoning trace for explainability."""

    trace_id: str
    negotiation_id: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    agent_name: str
    decision_point: str
    inputs: Dict[str, Any] = Field(default_factory=dict)
    reasoning: str
    outputs: Dict[str, Any] = Field(default_factory=dict)
    llm_used: bool = False


class NegotiationRequest(BaseModel):
    """Initial negotiation request from traveler."""

    request_id: str
    preferences: TravelerPreferences
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class NegotiationResponse(BaseModel):
    """Response to negotiation request."""

    negotiation_id: str
    status: NegotiationStatus
    current_round: int
    max_rounds: int
    offers: List[RankedOffer] = Field(default_factory=list)
    reasoning: Optional[str] = None
    next_actions: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class CounterOffer(BaseModel):
    """Counter-offer from traveler."""

    negotiation_id: str
    feedback: Optional[str] = None
    rejected_offer_ids: List[str] = Field(default_factory=list)
    adjusted_preferences: Optional[TravelerPreferences] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class NegotiationConfirmation(BaseModel):
    """Confirmation of selected offer."""

    negotiation_id: str
    selected_offer_id: str
    traveler_id: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class BookingResult(BaseModel):
    """Result of booking confirmation."""

    booking_id: str
    negotiation_id: str
    offer_id: str
    status: str  # "confirmed", "pending", "failed"
    confirmation_number: Optional[str] = None
    error_message: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class AgentMessage(BaseModel):
    """Generic message between agents."""

    message_id: str
    from_agent: str
    to_agent: str
    message_type: str
    payload: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.utcnow)
