"""ReasoningTraceAgent - Generates human-readable explanations."""

import json
from typing import List

from src.agents.base import LLMAgent
from src.models.messages import RankedOffer, TravelerPreferences
from src.models.state import NegotiationState


class ReasoningTraceAgent(LLMAgent):
    """Agent for generating explanations and reasoning traces."""

    def __init__(self, llm_enabled: bool = True):
        """Initialize ReasoningTraceAgent.

        Args:
            llm_enabled: Whether to use LLM features
        """
        super().__init__(name="ReasoningTraceAgent", llm_enabled=llm_enabled)

    async def validate(self, state: NegotiationState) -> bool:
        """Validate state for processing.

        Args:
            state: Current negotiation state

        Returns:
            True if valid
        """
        return len(state.ranked_offers) > 0

    async def explain_selection(
        self,
        ranked_offers: List[RankedOffer],
        preferences: TravelerPreferences,
        top_n: int = 3,
    ) -> str:
        """Generate explanation for why offers were selected and ranked.

        Args:
            ranked_offers: Ranked offers
            preferences: Traveler preferences
            top_n: Number of top offers to explain

        Returns:
            Human-readable explanation
        """
        if not self.llm_enabled or not self.llm_service:
            return self._generate_basic_explanation(ranked_offers, preferences, top_n)

        try:
            return await self._generate_llm_explanation(ranked_offers, preferences, top_n)
        except Exception as e:
            print(f"LLM explanation failed: {e}, using basic explanation")
            return self._generate_basic_explanation(ranked_offers, preferences, top_n)

    async def _generate_llm_explanation(
        self,
        ranked_offers: List[RankedOffer],
        preferences: TravelerPreferences,
        top_n: int,
    ) -> str:
        """Generate explanation using LLM.

        Args:
            ranked_offers: Ranked offers
            preferences: Traveler preferences
            top_n: Number of offers to explain

        Returns:
            Explanation text
        """
        top_offers = ranked_offers[:top_n]

        # Prepare offer summaries
        offers_data = []
        for ranked_offer in top_offers:
            offer = ranked_offer.offer
            score = ranked_offer.utility_score

            substitutions_summary = []
            for sub in offer.substitutions:
                substitutions_summary.append(
                    {
                        "type": sub.substitution_type,
                        "from": str(sub.original_value),
                        "to": str(sub.substituted_value),
                        "reason": sub.reason,
                        "impact": sub.impact_score,
                    }
                )

            offers_data.append(
                {
                    "rank": ranked_offer.rank,
                    "resort_name": offer.resort.name,
                    "location": f"{offer.resort.location}, {offer.resort.country}",
                    "check_in": str(offer.check_in_date),
                    "check_out": str(offer.check_out_date),
                    "nights": offer.num_nights,
                    "unit_type": offer.unit_type,
                    "total_cost": offer.total_cost,
                    "points_cost": offer.points_cost,
                    "cash_cost": offer.cash_cost,
                    "amenities": offer.resort.amenities[:5],  # Top 5
                    "rating": offer.resort.rating,
                    "utility_score": score.total_score,
                    "score_breakdown": score.component_scores,
                    "substitutions": substitutions_summary,
                    "perks": offer.perks,
                }
            )

        prompt = f"""You are an expert travel advisor explaining resort recommendations to a client.

CLIENT REQUEST:
{preferences.raw_request or "Resort exchange request"}

CLIENT PREFERENCES:
- Destination: {preferences.destination or "Flexible"}
- Check-in: {preferences.check_in_date or "Flexible"}
- Check-out: {preferences.check_out_date or "Flexible"}
- Guests: {preferences.num_guests}
- Unit Type: {preferences.unit_type or "Flexible"}
- Vacation Type: {preferences.vacation_type or "Any"}
- Preferred Amenities: {", ".join(preferences.amenities_preferred) if preferences.amenities_preferred else "None specified"}
- Budget: {preferences.max_budget_points or "Not specified"} points

TOP RECOMMENDATIONS:
{json.dumps(offers_data, indent=2)}

TASK:
Write a friendly, professional explanation (2-3 paragraphs) that:

1. Explains WHY the #1 ranked resort is the best match
2. Highlights key strengths of each top option
3. Explains any substitutions made and why they're beneficial
4. Addresses any trade-offs honestly
5. Helps the client make an informed decision

Be conversational, specific, and helpful. Focus on value and fit, not just features.

EXPLANATION:"""

        response = await self.llm_service.generate(prompt, temperature=0.7)
        return response.strip()

    def _generate_basic_explanation(
        self,
        ranked_offers: List[RankedOffer],
        preferences: TravelerPreferences,
        top_n: int,
    ) -> str:
        """Generate basic explanation without LLM.

        Args:
            ranked_offers: Ranked offers
            preferences: Traveler preferences
            top_n: Number of offers to explain

        Returns:
            Basic explanation text
        """
        if not ranked_offers:
            return "No offers available matching your criteria."

        top_offer = ranked_offers[0]
        offer = top_offer.offer
        score = top_offer.utility_score

        explanation = f"We found {len(ranked_offers)} matching resorts.\n\n"

        explanation += f"**Top Recommendation: {offer.resort.name}**\n"
        explanation += f"Location: {offer.resort.location}, {offer.resort.country}\n"
        explanation += f"Dates: {offer.check_in_date} to {offer.check_out_date} ({offer.num_nights} nights)\n"
        explanation += f"Unit: {offer.unit_type}\n"
        explanation += f"Total Cost: ${offer.total_cost:.2f}"

        if offer.points_cost:
            explanation += f" ({offer.points_cost:,} points)"

        explanation += f"\nMatch Score: {score.total_score:.1f}/100\n\n"

        # Explain why it's recommended
        top_scores = sorted(
            score.component_scores.items(), key=lambda x: x[1], reverse=True
        )[:3]

        explanation += "**Why this resort:**\n"
        for component, value in top_scores:
            explanation += f"- Excellent {component} match ({value:.1f}/100)\n"

        # Mention substitutions if any
        if offer.substitutions:
            explanation += f"\n**Adjustments made:** {len(offer.substitutions)} substitution(s) to improve availability:\n"
            for sub in offer.substitutions[:2]:  # Show top 2
                explanation += f"- {sub.substitution_type}: {sub.reason}\n"

        # Mention other options
        if len(ranked_offers) > 1:
            explanation += f"\n**Other options:** {len(ranked_offers) - 1} additional resort(s) available."

        return explanation

    async def process_with_llm(self, state: NegotiationState) -> NegotiationState:
        """Process with LLM capabilities.

        Args:
            state: Current state

        Returns:
            Updated state
        """
        if state.ranked_offers:
            explanation = await self.explain_selection(
                state.ranked_offers, state.current_preferences
            )
            state.current_explanation = explanation

            # Create reasoning trace
            trace = self.create_reasoning_trace(
                negotiation_id=state.negotiation_id,
                decision_point="Explanation Generation",
                inputs={
                    "num_offers": len(state.ranked_offers),
                    "top_score": state.ranked_offers[0].utility_score.total_score,
                },
                reasoning="Generated human-readable explanation for top offers",
                outputs={"explanation_length": len(explanation)},
            )
            state.reasoning_traces.append(trace)

        return state

    async def process_without_llm(self, state: NegotiationState) -> NegotiationState:
        """Process without LLM.

        Args:
            state: Current state

        Returns:
            Updated state
        """
        if state.ranked_offers:
            explanation = self._generate_basic_explanation(
                state.ranked_offers, state.current_preferences, 3
            )
            state.current_explanation = explanation

        return state
