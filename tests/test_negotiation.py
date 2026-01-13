"""Simple test to verify the negotiation workflow."""

import asyncio
from datetime import date, timedelta

from src.agents.broker_agent import ExchangeBrokerAgent
from src.models.messages import TravelerPreferences
from src.models.state import NegotiationState


async def test_basic_negotiation():
    """Test basic negotiation workflow."""
    print("=" * 60)
    print("Testing RCI Agent Negotiation System")
    print("=" * 60)
    print()

    # Create traveler preferences
    preferences = TravelerPreferences(
        traveler_id="test-user-123",
        destination="Colorado",
        check_in_date=date.today() + timedelta(days=60),
        check_out_date=date.today() + timedelta(days=67),
        num_guests=2,
        unit_type="1BR",
        amenities_preferred=["Pool", "Beach Access", "WiFi"],
        vacation_type="ski",
        max_budget_points=50000,
        raw_request="I want a ski resort in Colorado  for 7 nights",
    )

    print("Preferences:")
    print(f"   Destination: {preferences.destination}")
    print(f"   Dates: {preferences.check_in_date} to {preferences.check_out_date}")
    print(f"   Guests: {preferences.num_guests}")
    print(f"   Unit: {preferences.unit_type}")
    print(f"   Budget: {preferences.max_budget_points:,} points")
    print()

    # Create negotiation state
    state = NegotiationState(
        negotiation_id="test-negotiation-001",
        traveler_id=preferences.traveler_id,
        original_preferences=preferences,
        current_preferences=preferences,
        llm_enabled=True,  # Set to False to test without LLM
    )

    # Initialize broker
    print("Initializing ExchangeBrokerAgent...")
    broker = ExchangeBrokerAgent(llm_enabled=True)

    # Start negotiation
    print("Starting negotiation...")
    print()
    result = await broker.start_negotiation(state)

    # Display results
    print(f"Negotiation Status: {result.status}")
    print(f"Found {len(result.ranked_offers)} offers")
    print()

    if result.ranked_offers:
        print("Top 3 Offers:")
        print("-" * 60)
        for ranked_offer in result.ranked_offers[:3]:
            offer = ranked_offer.offer
            score = ranked_offer.utility_score

            print(f"\n#{ranked_offer.rank} - {offer.resort.name}")
            print(f"   Location: {offer.resort.location}, {offer.resort.country}")
            print(f"   Dates: {offer.check_in_date} to {offer.check_out_date}")
            print(f"   Unit: {offer.unit_type}")
            print(f"   Cost: ${offer.total_cost:.2f}", end="")
            if offer.points_cost:
                print(f" ({offer.points_cost:,} points)")
            else:
                print()
            print(f"   Score: {score.total_score:.1f}/100")

            if offer.substitutions:
                print(f"   Substitutions: {len(offer.substitutions)}")
                for sub in offer.substitutions:
                    print(f"      - {sub.substitution_type}: {sub.reason}")

    if result.explanation:
        print()
        print("=" * 60)
        print("Explanation:")
        print("=" * 60)
        print(result.explanation)
        print()

    print()
    print("=" * 60)
    print("Test completed successfully!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(test_basic_negotiation())

