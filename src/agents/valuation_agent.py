"""ValuationAgent - Scores and ranks offers based on utility."""

import math
from datetime import date
from typing import Dict, List

from src.agents.base import LLMAgent
from src.models.messages import Offer, RankedOffer, TravelerPreferences, UtilityScore
from src.models.state import NegotiationState


class ValuationAgent(LLMAgent):
    """Agent for scoring and ranking offers."""

    def __init__(self, llm_enabled: bool = True):
        """Initialize ValuationAgent.

        Args:
            llm_enabled: Whether to use LLM features
        """
        super().__init__(name="ValuationAgent", llm_enabled=llm_enabled)

    async def validate(self, state: NegotiationState) -> bool:
        """Validate state for processing.

        Args:
            state: Current negotiation state

        Returns:
            True if valid
        """
        return len(state.raw_offers) > 0

    async def score_offers(
        self, offers: List[Offer], preferences: TravelerPreferences
    ) -> List[UtilityScore]:
        """Score all offers based on preferences.

        Args:
            offers: List of offers to score
            preferences: Traveler preferences

        Returns:
            List of utility scores
        """
        # Calculate weights once for all offers (preference-based, not offer-specific)
        weights = await self._get_weights(preferences)
        
        scores = []
        for offer in offers:
            score = await self._calculate_utility_score(offer, preferences, weights)
            scores.append(score)

        return scores

    async def _calculate_utility_score(
        self, offer: Offer, preferences: TravelerPreferences, weights: Dict[str, float]
    ) -> UtilityScore:
        """Calculate utility score for an offer.

        Args:
            offer: Offer to score
            preferences: Traveler preferences
            weights: Pre-calculated scoring weights

        Returns:
            Utility score
        """
        component_scores: Dict[str, float] = {}
        penalties: Dict[str, float] = {}
        bonuses: Dict[str, float] = {}

        # 1. Price/Cost Score (0-100, lower cost = higher score)
        component_scores["cost"] = self._score_cost(offer, preferences)

        # 2. Date Match Score (0-100)
        if preferences.check_in_date and preferences.check_out_date:
            component_scores["dates"] = self._score_dates(offer, preferences)
        else:
            component_scores["dates"] = 50.0  # Neutral if no date preference

        # 3. Location Match Score (0-100)
        component_scores["location"] = self._score_location(offer, preferences)

        # 4. Amenities Match Score (0-100)
        component_scores["amenities"] = self._score_amenities(offer, preferences)

        # 5. Unit Type Match Score (0-100)
        component_scores["unit_type"] = self._score_unit_type(offer, preferences)

        # Apply penalties for substitutions
        for substitution in offer.substitutions:
            if substitution.impact_score < 0:
                penalties[substitution.substitution_type] = abs(substitution.impact_score)
            elif substitution.impact_score > 0:
                bonuses[substitution.substitution_type] = substitution.impact_score

        # Calculate weighted total using pre-calculated weights
        total_weight = sum(weights.values())

        weighted_sum = sum(
            component_scores[key] * weights.get(key, 1.0) for key in component_scores
        )
        
        # Normalize weighted sum to 0-100 range first
        if total_weight > 0:
            base_score = weighted_sum / total_weight
        else:
            base_score = 0.0

        # Apply penalties and bonuses
        total_penalty = sum(penalties.values())
        total_bonus = sum(bonuses.values())

        # Apply using the base score
        total_score = base_score - total_penalty + total_bonus

        # Normalize to 0-100
        total_score = max(0.0, min(100.0, total_score))

        return UtilityScore(
            offer_id=offer.offer_id,
            total_score=round(total_score, 2),
            component_scores=component_scores,
            penalties=penalties,
            bonuses=bonuses,
        )

    def _score_cost(self, offer: Offer, preferences: TravelerPreferences) -> float:
        """Score based on cost.

        Args:
            offer: Offer to score
            preferences: Traveler preferences

        Returns:
            Cost score (0-100)
        """
        # If budget specified, score based on how much under budget
        if preferences.max_budget_points and offer.points_cost:
            if offer.points_cost <= preferences.max_budget_points:
                ratio = offer.points_cost / preferences.max_budget_points
                return 100 * (1 - ratio)  # Lower cost = higher score
            else:
                # Over budget - penalty
                overage = (offer.points_cost - preferences.max_budget_points) / preferences.max_budget_points
                return max(0, 50 - (overage * 50))

        # No budget specified - use relative scoring
        # Assume reasonable range is 10k-100k points
        # Calculate a numeric total cost (approximated)
        numeric_cost = (offer.points_cost or 0) + ((offer.cash_cost or 0) / 0.02)
        normalized_cost = min(numeric_cost / 100000, 1.0)
        return 100 * (1 - normalized_cost)

    def _score_dates(self, offer: Offer, preferences: TravelerPreferences) -> float:
        """Score based on date match.

        Args:
            offer: Offer to score
            preferences: Traveler preferences

        Returns:
            Date score (0-100)
        """
        if not preferences.check_in_date:
            return 50.0

        # Calculate days difference
        days_diff = abs((offer.check_in_date - preferences.check_in_date).days)

        # Perfect match = 100
        if days_diff == 0:
            return 100.0

        # Within flexibility window = 70-99
        if days_diff <= preferences.date_flexibility_days:
            return 100 - (days_diff / preferences.date_flexibility_days) * 30

        # Outside window = penalty
        excess_days = days_diff - preferences.date_flexibility_days
        return max(0, 70 - (excess_days * 5))

    def _score_location(self, offer: Offer, preferences: TravelerPreferences) -> float:
        """Score based on location match.

        Args:
            offer: Offer to score
            preferences: Traveler preferences

        Returns:
            Location score (0-100)
        """
        if not preferences.destination:
            return 50.0  # Neutral if no preference

        # Simple string matching (would use embeddings in real implementation)
        destination_lower = preferences.destination.lower()
        location_lower = offer.resort.location.lower()
        country_lower = offer.resort.country.lower()

        if destination_lower in location_lower or destination_lower in country_lower:
            return 100.0

        # Check vacation type match
        if preferences.vacation_type:
            # This would ideally use resort metadata
            return 60.0

        return 30.0  # Different location

    def _score_amenities(self, offer: Offer, preferences: TravelerPreferences) -> float:
        """Score based on amenities match.

        Args:
            offer: Offer to score
            preferences: Traveler preferences

        Returns:
            Amenities score (0-100)
        """
        if not preferences.amenities_preferred:
            return 50.0

        # Calculate match percentage
        resort_amenities_lower = [a.lower() for a in offer.resort.amenities]
        preferred_amenities_lower = [a.lower() for a in preferences.amenities_preferred]

        matches = sum(
            1 for pref in preferred_amenities_lower if pref in resort_amenities_lower
        )

        if len(preferred_amenities_lower) == 0:
            return 50.0

        match_ratio = matches / len(preferred_amenities_lower)
        return 50 + (match_ratio * 50)  # 50-100 range

    def _score_unit_type(self, offer: Offer, preferences: TravelerPreferences) -> float:
        """Score based on unit type match.

        Args:
            offer: Offer to score
            preferences: Traveler preferences

        Returns:
            Unit type score (0-100)
        """
        if not preferences.unit_type:
            return 50.0

        if offer.unit_type.lower() == preferences.unit_type.lower():
            return 100.0

        # Partial match (e.g., "1BR" vs "1 Bedroom")
        if preferences.unit_type.lower() in offer.unit_type.lower():
            return 80.0

        return 30.0

    async def _get_weights(self, preferences: TravelerPreferences) -> Dict[str, float]:
        """Get scoring weights, optionally using LLM for contextual adjustment.

        Args:
            preferences: Traveler preferences

        Returns:
            Weight dictionary
        """
        # Default weights
        default_weights = {
            "cost": 1.2,
            "dates": 1.5,
            "location": 1.3,
            "amenities": 0.8,
            "unit_type": 1.0,
        }

        if self.llm_enabled and self.llm_service:
            try:
                return await self._adjust_weights_with_llm(preferences, default_weights)
            except Exception:
                return default_weights
        else:
            return default_weights

    async def _adjust_weights_with_llm(
        self, preferences: TravelerPreferences, default_weights: Dict[str, float]
    ) -> Dict[str, float]:
        """Adjust weights using LLM based on context.

        Args:
            preferences: Traveler preferences
            default_weights: Default weight values

        Returns:
            Adjusted weights
        """
        prompt = f"""Given traveler preferences, adjust the importance weights for scoring resort offers.

Preferences:
- Destination: {preferences.destination or "Flexible"}
- Dates: {preferences.check_in_date or "Flexible"}
- Budget: {preferences.max_budget_points or "Not specified"} points
- Vacation Type: {preferences.vacation_type or "Any"}
- Special Requests: {preferences.special_requests or "None"}

Default weights (1.0 = normal importance):
{default_weights}

Adjust weights based on context. For example:
- If dates are very specific, increase "dates" weight
- If budget is tight, increase "cost" weight
- If destination is specific, increase "location" weight

Respond with JSON only, same keys as default weights."""

        try:
            result = await self.llm_service.generate_structured(prompt, default_weights)
            return result
        except Exception:
            return default_weights

    def _deduplicate_offers(self, offers: List[Offer]) -> List[Offer]:
        """Remove duplicate offers based on resort, dates, unit type, and substitutions.
        
        Args:
            offers: List of offers to deduplicate
            
        Returns:
            Deduplicated list of offers
        """
        seen = set()
        unique_offers = []
        
        for offer in offers:
            # Create substitution signature (sorted tuple of substitution types)
            substitution_signature = tuple(sorted(
                sub.substitution_type.value for sub in offer.substitutions
            ))
            
            # Create a unique key based on resort, dates, unit type, and substitutions
            key = (
                offer.resort.resort_id,
                offer.check_in_date,
                offer.check_out_date,
                offer.unit_type,
                substitution_signature  # Include substitutions in key
            )
            
            if key not in seen:
                seen.add(key)
                unique_offers.append(offer)
        
        return unique_offers

    async def rank_offers(
        self, offers: List[Offer], preferences: TravelerPreferences
    ) -> List[RankedOffer]:
        """Score and rank offers.

        Args:
            offers: List of offers
            preferences: Traveler preferences

        Returns:
            Ranked offers
        """
        # Score all offers
        scores = await self.score_offers(offers, preferences)

        # Create ranked offers
        ranked = []
        for offer, score in zip(offers, scores):
            ranked.append(RankedOffer(rank=0, offer=offer, utility_score=score))

        # Sort by score descending
        ranked.sort(key=lambda x: x.utility_score.total_score, reverse=True)

        # Assign ranks
        for i, ranked_offer in enumerate(ranked):
            ranked_offer.rank = i + 1

        return ranked

    async def process_with_llm(self, state: NegotiationState) -> NegotiationState:
        """Process with LLM capabilities.

        Args:
            state: Current state

        Returns:
            Updated state
        """
        # Score ALL accumulated offers from all rounds
        offers_to_rank = state.all_offers if state.all_offers else state.raw_offers
        
        # Deduplicate offers before ranking
        deduplicated_offers = self._deduplicate_offers(offers_to_rank)
        
        ranked_offers = await self.rank_offers(
            deduplicated_offers, state.current_preferences
        )
        
        # Keep top 5 offers
        state.ranked_offers = ranked_offers[:5]

        # Create reasoning trace
        if ranked_offers:
            best_offer = ranked_offers[0]
            trace = self.create_reasoning_trace(
                negotiation_id=state.negotiation_id,
                decision_point="Offer Ranking",
                inputs={
                    "num_total_offers": len(offers_to_rank),
                    "num_after_dedup": len(deduplicated_offers),
                    "preferences": state.current_preferences.model_dump(),
                },
                reasoning=f"Ranked {len(deduplicated_offers)} unique offers from {len(offers_to_rank)} total. Top offer: {best_offer.offer.resort.name} with score {best_offer.utility_score.total_score}",
                outputs={"top_offer_id": best_offer.offer.offer_id},
            )
            state.reasoning_traces.append(trace)

        return state

    async def process_without_llm(self, state: NegotiationState) -> NegotiationState:
        """Process without LLM (same logic, no weight adjustment).

        Args:
            state: Current state

        Returns:
            Updated state
        """
        return await self.process_with_llm(state)
