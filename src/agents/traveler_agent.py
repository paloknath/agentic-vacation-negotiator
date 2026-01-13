"""TravelerAgent - Represents traveler intent and preferences."""

import json
import uuid
from typing import Optional

from src.agents.base import LLMAgent
from src.models.messages import TravelerPreferences
from src.models.state import NegotiationState


class TravelerAgent(LLMAgent):
    """Agent representing the traveler's interests and preferences."""

    def __init__(self, llm_enabled: bool = True):
        """Initialize TravelerAgent.

        Args:
            llm_enabled: Whether to use LLM features
        """
        super().__init__(name="TravelerAgent", llm_enabled=llm_enabled)

    async def validate(self, state: NegotiationState) -> bool:
        """Validate state for processing.

        Args:
            state: Current negotiation state

        Returns:
            True if valid
        """
        return state.traveler_id is not None

    async def parse_natural_language_request(self, request: str) -> TravelerPreferences:
        """Parse natural language request into structured preferences.

        Args:
            request: Natural language request

        Returns:
            Structured preferences
        """
        if self.llm_enabled and self.llm_service:
            return await self._parse_with_llm(request)
        else:
            return await self._parse_with_fallback(request)

    async def _parse_with_llm(self, request: str) -> TravelerPreferences:
        """Parse request using LLM.

        Args:
            request: Natural language request

        Returns:
            Structured preferences
        """
        prompt = f"""Parse the following travel request into structured data.

Travel Request: "{request}"

Extract the following information:
- destination: The desired location (city, country, or region)
- check_in_date: Check-in date (YYYY-MM-DD format, or null if not specified)
- check_out_date: Check-out date (YYYY-MM-DD format, or null if not specified)
- num_guests: Number of guests (default 2)
- unit_type: Unit type preference (e.g., "1BR", "2BR", "Studio", or null)
- amenities_preferred: List of preferred amenities
- vacation_type: Type of vacation (e.g., "beach", "ski", "city", "adventure")
- date_flexibility_days: How flexible on dates (default 7)
- destination_flexible: Whether destination is flexible (true/false)

Respond with JSON only."""

        schema = {
            "destination": "string or null",
            "check_in_date": "string (YYYY-MM-DD) or null",
            "check_out_date": "string (YYYY-MM-DD) or null",
            "num_guests": "integer",
            "unit_type": "string or null",
            "amenities_preferred": ["string"],
            "vacation_type": "string or null",
            "date_flexibility_days": "integer",
            "destination_flexible": "boolean",
        }

        try:
            result = await self.llm_service.generate_structured(prompt, schema)

            return TravelerPreferences(
                traveler_id=str(uuid.uuid4()),
                destination=result.get("destination"),
                check_in_date=result.get("check_in_date"),
                check_out_date=result.get("check_out_date"),
                num_guests=result.get("num_guests", 2),
                unit_type=result.get("unit_type"),
                amenities_preferred=result.get("amenities_preferred", []),
                vacation_type=result.get("vacation_type"),
                date_flexibility_days=result.get("date_flexibility_days", 7),
                destination_flexible=result.get("destination_flexible", True),
                raw_request=request,
            )

        except Exception as e:
            print(f"LLM parsing failed: {e}, falling back to rule-based")
            return await self._parse_with_fallback(request)

    async def _parse_with_fallback(self, request: str) -> TravelerPreferences:
        """Parse request using simple rule-based extraction.

        Args:
            request: Natural language request

        Returns:
            Basic structured preferences
        """
        # Simple keyword extraction
        request_lower = request.lower()

        # Extract vacation type
        vacation_type = None
        if any(word in request_lower for word in ["beach", "ocean", "sea", "coast"]):
            vacation_type = "beach"
        elif any(word in request_lower for word in ["ski", "snow", "mountain"]):
            vacation_type = "ski"
        elif any(word in request_lower for word in ["city", "urban", "downtown"]):
            vacation_type = "city"

        # Extract basic amenities
        amenities = []
        if "pool" in request_lower:
            amenities.append("pool")
        if "spa" in request_lower:
            amenities.append("spa")
        if "kitchen" in request_lower:
            amenities.append("kitchen")
        if "wifi" in request_lower or "internet" in request_lower:
            amenities.append("wifi")

        return TravelerPreferences(
            traveler_id=str(uuid.uuid4()),
            destination=None,  # Requires form input
            vacation_type=vacation_type,
            amenities_preferred=amenities,
            raw_request=request,
        )

    async def explain_offers(
        self, ranked_offers: list, preferences: TravelerPreferences
    ) -> str:
        """Generate human-readable explanation of offers.

        Args:
            ranked_offers: List of ranked offers
            preferences: Traveler preferences

        Returns:
            Explanation text
        """
        if not ranked_offers:
            return "No offers available matching your criteria."

        if self.llm_enabled and self.llm_service:
            return await self._explain_with_llm(ranked_offers, preferences)
        else:
            return self._explain_without_llm(ranked_offers)

    async def _explain_with_llm(
        self, ranked_offers: list, preferences: TravelerPreferences
    ) -> str:
        """Generate explanation using LLM.

        Args:
            ranked_offers: List of ranked offers
            preferences: Traveler preferences

        Returns:
            Explanation text
        """
        top_offers = ranked_offers[:3]  # Top 3 offers

        offers_summary = []
        for ranked_offer in top_offers:
            offer = ranked_offer.offer
            score = ranked_offer.utility_score
            offers_summary.append(
                {
                    "rank": ranked_offer.rank,
                    "resort_name": offer.resort.name,
                    "location": offer.resort.location,
                    "check_in": str(offer.check_in_date),
                    "nights": offer.num_nights,
                    "unit_type": offer.unit_type,
                    "total_cost": offer.total_cost,
                    "score": score.total_score,
                    "substitutions": [
                        {
                            "type": sub.substitution_type,
                            "reason": sub.reason,
                        }
                        for sub in offer.substitutions
                    ],
                }
            )

        prompt = f"""You are a helpful travel advisor. Explain the top resort offers to a traveler.

Original Request: {preferences.raw_request or "Resort exchange"}

Traveler Preferences:
- Destination: {preferences.destination or "Flexible"}
- Dates: {preferences.check_in_date or "Flexible"} to {preferences.check_out_date or "Flexible"}
- Guests: {preferences.num_guests}
- Vacation Type: {preferences.vacation_type or "Any"}

Top Offers:
{json.dumps(offers_summary, indent=2)}

Provide a friendly, concise summary (2-3 paragraphs) explaining:
1. Why the top offer is recommended
2. Key highlights of each option
3. Any trade-offs or substitutions made

Be conversational and helpful."""

        try:
            return await self.llm_service.generate(prompt, temperature=0.7)
        except Exception:
            return self._explain_without_llm(ranked_offers)

    def _explain_without_llm(self, ranked_offers: list) -> str:
        """Generate basic explanation without LLM.

        Args:
            ranked_offers: List of ranked offers

        Returns:
            Basic explanation text
        """
        if not ranked_offers:
            return "No offers available."

        top_offer = ranked_offers[0]
        offer = top_offer.offer

        explanation = f"We found {len(ranked_offers)} matching resorts. "
        explanation += f"Top recommendation: {offer.resort.name} in {offer.resort.location}. "
        explanation += f"Check-in: {offer.check_in_date}, {offer.num_nights} nights, "
        explanation += f"Total cost: {offer.total_cost}."

        if offer.substitutions:
            explanation += f" This offer includes {len(offer.substitutions)} adjustment(s) to better match availability."

        return explanation

    async def process_with_llm(self, state: NegotiationState) -> NegotiationState:
        """Process with LLM capabilities.

        Args:
            state: Current state

        Returns:
            Updated state
        """
        # TravelerAgent mainly used for parsing and explaining
        # State processing happens in other agents
        return state

    async def process_without_llm(self, state: NegotiationState) -> NegotiationState:
        """Process without LLM.

        Args:
            state: Current state

        Returns:
            Updated state
        """
        return state
