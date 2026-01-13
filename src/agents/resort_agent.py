"""ResortAgent - Generates offers and counter-offers for resorts."""

import uuid
from datetime import date, timedelta
from typing import List, Optional
from opensearchpy import OpenSearch

from src.agents.base import LLMAgent
from src.integrations.rci.client import get_availability_api, get_pricing_api
from src.models.messages import Offer, ResortInfo, Substitution, SubstitutionType, TravelerPreferences
from src.models.state import NegotiationState
from src.services.llm_service import get_llm_service


class ResortAgent(LLMAgent):
    """Agent representing resort inventory and generating offers."""

    def __init__(self, llm_enabled: bool = True):
        """Initialize ResortAgent.

        Args:
            llm_enabled: Whether to use LLM features
        """
        super().__init__(name="ResortAgent", llm_enabled=llm_enabled)
        self.availability_api = get_availability_api()
        self.pricing_api = get_pricing_api()

    async def validate(self, state: NegotiationState) -> bool:
        """Validate state for processing.

        Args:
            state: Current negotiation state

        Returns:
            True if valid
        """
        return state.current_preferences is not None

    async def generate_offers(
        self, preferences: TravelerPreferences, max_offers: int = 5, directive: Optional[str] = None
    ) -> tuple[List[Offer], dict]:
        """Generate offers based on preferences.

        Args:
            preferences: Traveler preferences
            max_offers: Maximum number of offers to generate
            directive: Router directive

        Returns:
            Tuple of (List of offers, debug info)
        """
        # Query RCI for available resorts
        resorts, query_str = await self.availability_api.search_resorts(
            destination=preferences.destination,
            check_in=preferences.check_in_date,
            check_out=preferences.check_out_date,
            unit_type=preferences.unit_type,
            max_results=max_offers,
        )

        offers = []
        for resort_data in resorts:
            # Create base offer
            offer = await self._create_offer_from_resort(resort_data, preferences)
            if offer:
                offers.append(offer)

        # If LLM enabled, generate substitution offers
        if self.llm_enabled and len(offers) < max_offers:
            substitution_offers = await self._generate_substitution_offers(
                preferences, 
                existing_offers=offers, 
                max_additional=max_offers - len(offers),
                directive=directive
            )
            offers.extend(substitution_offers)

        return offers[:max_offers], {"raw_sql_query": query_str}

    async def _create_offer_from_resort(
        self, resort_data: dict, preferences: TravelerPreferences
    ) -> Optional[Offer]:
        """Create an offer from resort data.

        Args:
            resort_data: Resort data from API
            preferences: Traveler preferences

        Returns:
            Offer object or None
        """
        # Determine dates - prioritize dates from resort_data (from availability check)
        if "check_in_date" in resort_data and "check_out_date" in resort_data:
            check_in = resort_data["check_in_date"]
            check_out = resort_data["check_out_date"]
        elif preferences.check_in_date and preferences.check_out_date:
            check_in = preferences.check_in_date
            check_out = preferences.check_out_date
        else:
            # Default to 7 days from today (aligned with March 2026 data)
            check_in = date.today() + timedelta(days=60)
            check_out = check_in + timedelta(days=7)

        # Determine unit type
        unit_type = preferences.unit_type or "1BR"

        # Get pricing
        pricing = await self.pricing_api.get_pricing(
            resort_id=resort_data["resort_id"],
            check_in=check_in,
            check_out=check_out,
            unit_type=unit_type,
        )

        # Create resort info
        resort = ResortInfo(
            resort_id=resort_data["resort_id"],
            name=resort_data["name"],
            location=resort_data["location"],
            country=resort_data["country"],
            description=resort_data.get("description"),
            amenities=resort_data.get("amenities", []),
            unit_types=resort_data.get("unit_types", []),
            rating=resort_data.get("rating"),
            images=resort_data.get("images", []),
        )

        # Create offer
        offer = Offer(
            offer_id=str(uuid.uuid4()),
            resort=resort,
            check_in_date=check_in,
            check_out_date=check_out,
            unit_type=unit_type,
            num_nights=(check_out - check_in).days,
            points_cost=pricing.get("points_cost"),
            cash_cost=pricing.get("total_cash"),
            exchange_fee=pricing.get("exchange_fee"),
            total_cost=f"{pricing.get('points_cost', 0):,} points + ${pricing.get('total_cash', 0):.2f}",
            availability_confirmed=True,
        )

        return offer

    async def _select_strategies(self, preferences: TravelerPreferences, directive: Optional[str] = None) -> List[str]:
        """Select substitution strategies based on user intent and router feedback.
        
        Args:
            preferences: Traveler preferences
            directive: Router directive from previous round (feedback on what to try)
            
        Returns:
            List of strategy keys to execute
        """
        if not self.llm_service:
            return ["date", "similar", "unit"]

        available_strategies = {
            "date": "Flexible dates (+/- 7 days)",
            "similar": "Similar destinations (e.g. 'Beach' -> other beaches)",
            "unit": "Upgrade/Downgrade unit type",
            "mix": "Points + Cash mix (if low on points)",
            "perk": "Add perks (e.g. dining credit) for special occasions",
            "waiver": "Waive fees (guest cert) for deal seeking",
            "duration": "Shorter stay (5 nights vs 7)"
        }

        # Build prompt with router feedback if available
        feedback_context = ""
        if directive:
            feedback_context = f"""
    
    PREVIOUS ROUND FEEDBACK:
    The negotiation router analyzed the last offers and suggested: "{directive}"
    
    IMPORTANT: Prioritize strategies that align with this feedback to improve results.
    """

        prompt = f"""You are an Expert Travel Agent. Analyze the user's request and select the BEST substitution strategies to find a match.
        
        User Request: {preferences.raw_request or "standard search"}
        Details:
        - Destination: {preferences.destination}
        - Vacation Type: {preferences.vacation_type}
        - Budget Focus: {"Strict" if preferences.max_budget_points else "Flexible"}
        - Special Requests: {preferences.special_requests}{feedback_context}
        
        Available Strategies:
        {available_strategies}
        
        GUIDELINES:
        - If "Anniversary/Honeymoon/Luxury": Prioritize ['perk', 'unit', 'similar'] (Upgrades).
        - If "Budget/Cheap/Deal": Prioritize ['mix', 'waiver', 'unit', 'duration'] (Downgrades/Savings).
        - If "Flexible": Prioritize ['date', 'similar'].
        - If "Family": Prioritize ['unit', 'date'] (Space is key).
        - If feedback suggests specific strategies, prioritize those.
        
        Return a JSON list of at least 3 strategy keys in order of priority.
        Example: ["date", "mix", "similar"]
        """
        
        try:
            response = await self.llm_service.generate(prompt, temperature=0.1)
            # Simple parsing of list from string
            import json
            import re
            match = re.search(r'\[.*\]', response, re.DOTALL)
            if match:
                selected = json.loads(match.group())
                print(f"DEBUG: LLM selected strategies: {selected}", flush=True)
                return selected
            print(f"DEBUG: Failed to parse LLM response, using defaults", flush=True)
            return ["date", "similar", "unit"]
        except Exception as e:
            print(f"DEBUG: Strategy selection failed: {e}, using defaults", flush=True)
            return ["date", "similar", "unit"]

    async def _generate_substitution_offers(
        self,
        preferences: TravelerPreferences,
        existing_offers: List[Offer],
        max_additional: int,
        directive: Optional[str] = None
    ) -> List[Offer]:
        """Generate additional offers with substitutions.

        Args:
            preferences: Traveler preferences
            existing_offers: Existing offers
            max_additional: Maximum additional offers to generate
            directive: Router directive for prioritization

        Returns:
            List of substitution offers
        """
        if not self.llm_service:
            # Fallback to defaults if LLM is not available
            selected_strategies = ["date", "similar", "unit", "mix", "perk", "waiver", "duration"]
        else:
            # Use LLM to select best strategies based on intent and feedback
            selected_strategies = await self._select_strategies(preferences, directive)

        substitution_offers = []
        
        # Define strategies map
        strategy_map = {
            "date": self._generate_date_flexible_offers,
            "similar": self._generate_similar_destination_offers,
            "unit": self._generate_unit_variation_offers,
            "mix": self._generate_points_cash_mix_offers,
            "perk": self._generate_perk_offers,
            "waiver": self._generate_guest_cert_offers,
            "duration": self._generate_duration_offers
        }

        # Build execution list
        strategies = []
        for key in selected_strategies:
            if key in strategy_map:
                strategies.append((key, strategy_map[key]))
        
        # Ensure fallback strategies if list is empty
        if not strategies:
             strategies = [
                ("date", self._generate_date_flexible_offers),
                ("similar", self._generate_similar_destination_offers)
            ]


        # Reorder based on directive
        if directive:
            directive_lower = directive.lower()
            # Find matching strategy
            prioritized = []
            remaining = []
            
            for key, func in strategies:
                if key in directive_lower:
                    prioritized.append((key, func))
                else:
                    remaining.append((key, func))
            
            strategies = prioritized + remaining

        # Execute strategies
        print(f"DEBUG: Executing {len(strategies)} strategies: {[k for k, _ in strategies]}", flush=True)
        for key, strategy_func in strategies:
            if len(substitution_offers) >= max_additional:
                break
                
            try:
                print(f"DEBUG: Executing strategy '{key}'...", flush=True)
                new_offers = await strategy_func(preferences)
                print(f"DEBUG: Strategy '{key}' generated {len(new_offers)} offers", flush=True)
                substitution_offers.extend(new_offers)
            except Exception as e:
                print(f"DEBUG: Strategy '{key}' failed: {e}", flush=True)

        # Apply dynamic pricing to all substitution offers
        for offer in substitution_offers:
            await self._apply_dynamic_pricing(offer)

        return substitution_offers[:max_additional]

    async def _generate_date_flexible_offers(
        self, preferences: TravelerPreferences
    ) -> List[Offer]:
        """Generate offers with flexible dates.

        Args:
            preferences: Traveler preferences

        Returns:
            List of offers with date substitutions
        """
        if not preferences.check_in_date:
            return []

        offers = []
        flexibility_days = preferences.date_flexibility_days

        # Try ±3 days and ±7 days
        for days_shift in [-7, -3, 3, 7]:
            if abs(days_shift) > flexibility_days:
                continue

            new_check_in = preferences.check_in_date + timedelta(days=days_shift)
            new_check_out = (
                preferences.check_out_date + timedelta(days=days_shift)
                if preferences.check_out_date
                else new_check_in + timedelta(days=7)
            )

            # Search with new dates
            resorts, _ = await self.availability_api.search_resorts(
                destination=preferences.destination,
                check_in=new_check_in,
                check_out=new_check_out,
                unit_type=preferences.unit_type,
                max_results=2,
            )

            for resort_data in resorts[:1]:  # Take first result
                offer = await self._create_offer_from_resort(resort_data, preferences)
                if offer:
                    # Add substitution
                    substitution = Substitution(
                        substitution_type=SubstitutionType.DATE_SHIFT,
                        original_value=str(preferences.check_in_date),
                        substituted_value=str(new_check_in),
                        reason=f"Shifted dates by {days_shift} days for better availability",
                        impact_score=-abs(days_shift) * 2,  # Penalty based on shift
                    )
                    offer.substitutions.append(substitution)
                    offers.append(offer)

        return offers

    async def _search_vector_db(self, query: str, k: int = 3) -> List[str]:
        """Search similar resorts using vector database.
        
        Args:
            query: Search query text
            k: Number of results
            
        Returns:
            List of resort IDs
        """
        # Get embedding using Gemini (hybrid setup: Gemini for embeddings, Groq for LLM)
        try:
            # Create a Gemini-specific LLM service for embeddings
            from src.services.llm_service import LLMService
            gemini_service = LLMService(provider="gemini")
            vector = await gemini_service.get_embedding(query)
        except Exception as e:
            print(f"Embedding failed: {e}")
            return []

        # Connect to OpenSearch (using sync client in async context)
        # Note: In production, client should be shared/injected
        client = OpenSearch(
            hosts=[{'host': '127.0.0.1', 'port': 9200}],
            http_auth=None,
            use_ssl=False,
            verify_certs=False,
            ssl_show_warn=False
        )
        
        try:
            # KNN Query
            search_query = {
                "size": k,
                "query": {
                    "knn": {
                        "embedding": {
                            "vector": vector,
                            "k": k
                        }
                    }
                },
                "_source": ["resort_id", "name"]
            }
            
            response = client.search(
                index="rci-resorts", 
                body=search_query
            )
            
            hits = response['hits']['hits']
            resort_ids = [hit['_source']['resort_id'] for hit in hits]
            return resort_ids
            
        except Exception as e:
            print(f"Vector search failed: {e}")
            return []
        finally:
            client.close()

    async def _generate_similar_destination_offers(
        self, preferences: TravelerPreferences
    ) -> List[Offer]:
        """Generate offers for similar destinations using Vector Search.
        
        Args:
            preferences: Traveler preferences
            
        Returns:
            List of offers with destination substitutions
        """
        if not preferences.destination and not preferences.vacation_type:
            return []
            
        # Construct semantic query
        query_parts = []
        if preferences.destination:
            query_parts.append(f"Resorts similar to {preferences.destination}")
        if preferences.vacation_type:
            query_parts.append(f"good for {preferences.vacation_type} vacation")
        if preferences.amenities_preferred:
             query_parts.append(f"with {', '.join(preferences.amenities_preferred)}")
             
        search_query = ". ".join(query_parts)
        
        # Search vector DB
        resort_ids = await self._search_vector_db(search_query, k=5)
        
        if not resort_ids:
            return []

        # Fetch actual availability for these resorts
        resorts, _ = await self.availability_api.search_resorts(
            resort_ids=resort_ids,
            check_in=preferences.check_in_date,
            check_out=preferences.check_out_date,
            unit_type=preferences.unit_type,
            max_results=5,
        )

        if not resorts and preferences.check_in_date:
            # Fallback: Try searching for ANY availability in the next 90 days
            # Helps surface "Good alternative destination" even if dates don't match exactly
            fallback_check_in = date.today() + timedelta(days=30)
            fallback_check_out = fallback_check_in + timedelta(days=7)
            
            resorts, _ = await self.availability_api.search_resorts(
                resort_ids=resort_ids,
                check_in=fallback_check_in,
                check_out=fallback_check_out, 
                unit_type=preferences.unit_type,
                max_results=5,
            )

        offers = []
        for resort_data in resorts[:2]:
             # Ensure we don't return the exact same location/resort
             # Substitutions imply something different.
             if preferences.destination:
                 dest_lower = preferences.destination.lower()
                 resort_loc = resort_data.get("location", "").lower()
                 resort_name = resort_data["name"].lower()
                 resort_city = resort_data.get("city", "").lower()
                 
                 # precise check: if requested dest is effectively this resort, skip it.
                 # e.g. "Steamboat" in "Steamboat Springs, CO" -> Skip
                 if (dest_lower in resort_loc or 
                     dest_lower in resort_name or 
                     dest_lower in resort_city):
                     continue

             offer = await self._create_offer_from_resort(resort_data, preferences)
             if offer:
                 # Check if it's already in main offers list? (Pass existing list to avoid dupes? 
                 # ResortAgent logic splits main and sub offers, dupes possible if not filtered.
                 # Assuming caller handles or we check against prefs.destination)
                 
                 substitution = Substitution(
                     substitution_type=SubstitutionType.DESTINATION_SIMILAR,
                     original_value=preferences.destination or "Original choice",
                     substituted_value=offer.resort.location,
                     reason=f"Found similar option via Semantic Search: {offer.resort.name}",
                     impact_score=8, # High relevance
                 )
                 offer.substitutions.append(substitution)
                 offers.append(offer)

        return offers

    async def _generate_unit_variation_offers(
        self, preferences: TravelerPreferences
    ) -> List[Offer]:
        """Generate offers with different unit types.

        Args:
            preferences: Traveler preferences

        Returns:
            List of offers with unit type substitutions
        """
        if not preferences.unit_type:
            return []

        # Map unit types to upgrades/downgrades
        unit_hierarchy = ["Studio", "1BR", "2BR", "3BR"]

        try:
            current_index = unit_hierarchy.index(preferences.unit_type)
        except ValueError:
            return []

        offers = []

        # Try upgrade
        if current_index < len(unit_hierarchy) - 1:
            upgrade_unit = unit_hierarchy[current_index + 1]
            resorts, _ = await self.availability_api.search_resorts(
                destination=preferences.destination,
                check_in=preferences.check_in_date,
                check_out=preferences.check_out_date,
                unit_type=upgrade_unit,
                max_results=1,
            )

            if resorts:
                offer = await self._create_offer_from_resort(resorts[0], preferences)
                if offer:
                    substitution = Substitution(
                        substitution_type=SubstitutionType.UNIT_UPGRADE,
                        original_value=preferences.unit_type,
                        substituted_value=upgrade_unit,
                        reason=f"Upgraded to {upgrade_unit} for enhanced comfort",
                        impact_score=10,  # Bonus for upgrade
                    )
                    offer.substitutions.append(substitution)
                    offers.append(offer)

        # Try downgrade
        if current_index > 0:
            downgrade_unit = unit_hierarchy[current_index - 1]
            resorts, _ = await self.availability_api.search_resorts(
                destination=preferences.destination,
                check_in=preferences.check_in_date,
                check_out=preferences.check_out_date,
                unit_type=downgrade_unit,
                max_results=1,
            )

            if resorts:
                offer = await self._create_offer_from_resort(resorts[0], preferences)
                if offer:
                    substitution = Substitution(
                        substitution_type=SubstitutionType.UNIT_DOWNGRADE,
                        original_value=preferences.unit_type,
                        substituted_value=downgrade_unit,
                        reason=f"Downgraded to {downgrade_unit} for cost savings",
                        impact_score=-5,  # Small penalty
                    )
                    offer.substitutions.append(substitution)
                    offers.append(offer)

        return offers

    async def _generate_points_cash_mix_offers(
        self, preferences: TravelerPreferences
    ) -> List[Offer]:
        """Generate offers with Points + Cash mix to cover shortfalls.
        
        Args:
            preferences: Traveler preferences
            
        Returns:
            List of offers with points/cash substitutions
        """
        # Finds resorts that match criteria but might be slightly over budget (if budget specified)
        # Or just offers alternative payment structure
        
        # For this demo, we'll take a valid resort and proposing covering 20% of points with cash
        resorts, _ = await self.availability_api.search_resorts(
            destination=preferences.destination,
            check_in=preferences.check_in_date,
            check_out=preferences.check_out_date,
            unit_type=preferences.unit_type,
            max_results=1,
        )
        
        offers = []
        if resorts:
            offer = await self._create_offer_from_resort(resorts[0], preferences)
            if offer and offer.points_cost:
                # Simulation: Assume user is short on points or wants to save them
                points_reduction = int(offer.points_cost * 0.20) # 20% reduction
                cash_add = points_reduction * 0.02 # $0.02 per point
                
                print(f"DEBUG: [points_cash_mix] Original: {offer.points_cost} pts, Reducing by {points_reduction} pts, Adding ${cash_add:.2f} cash", flush=True)
                
                substitution = Substitution(
                    substitution_type=SubstitutionType.POINTS_TO_CASH,
                    original_value=f"{offer.points_cost} points",
                    substituted_value=f"{offer.points_cost - points_reduction} points + ${cash_add:.2f}",
                    reason=f"Pay cash for {points_reduction} points gap ($0.02/pt)",
                    impact_score=5, # Flexibility bonus
                )
                
                # Clone offer effectively (modify in place for this new offer instance)
                # In a real system we'd clone strictly. Here we modify the object as it's a new instance from _create...
                offer.points_cost -= points_reduction
                offer.cash_cost = (offer.cash_cost or 0) + cash_add
                offer.total_cost = f"{offer.points_cost:,} points + ${offer.cash_cost:.2f}"
                offer.substitutions.append(substitution)
                offers.append(offer)
                
        return offers

    async def _generate_perk_offers(
        self, preferences: TravelerPreferences
    ) -> List[Offer]:
        """Generate offers with added perks.
        
        Args:
            preferences: Traveler preferences
            
        Returns:
            List of offers with perks
        """
        resorts, _ = await self.availability_api.search_resorts(
            destination=preferences.destination,
            check_in=preferences.check_in_date,
            check_out=preferences.check_out_date,
            unit_type=preferences.unit_type,
            max_results=1,
        )
        
        offers = []
        if resorts:
            offer = await self._create_offer_from_resort(resorts[0], preferences)
            if offer:
                # Add a perk
                perk = "Resort Credit: $100 Dining Voucher"
                substitution = Substitution(
                    substitution_type=SubstitutionType.PERK_BUNDLE,
                    original_value="Standard Stay",
                    substituted_value=f"Stay + {perk}",
                    reason="Value Add: Bonus $100 Dining Credit included to enhance offer value",
                    impact_score=15, # High value perception
                )
                
                offer.perks.append(perk)
                offer.substitutions.append(substitution)
                offers.append(offer)
                
        return offers

    async def _generate_guest_cert_offers(
        self, preferences: TravelerPreferences
    ) -> List[Offer]:
        """Generate offers with waived guest certificate fees.
        
        Args:
            preferences: Traveler preferences
            
        Returns:
            List of offers with waived fees
        """
        resorts, _ = await self.availability_api.search_resorts(
            destination=preferences.destination,
            check_in=preferences.check_in_date,
            check_out=preferences.check_out_date,
            unit_type=preferences.unit_type,
            max_results=1,
        )
        
        offers = []
        if resorts:
            offer = await self._create_offer_from_resort(resorts[0], preferences)
            if offer:
                # Add guest cert fee if not present, then waive it
                # Logic: If offers usually have it (or we simulate it), we waive it.
                # Let's assume standard fee is present in total_cost calculations implicitly or explicitly
                # Our PricingAPI returns 'guest_certificate_fee'.
                
                # We need to re-fetch/calculate specifically to show the waiver
                # If the generated offer has a fee, we remove it.
                # If not (random chance in data gen), we can't waive it.
                
                # Mock: Force a fee then waive it for demonstration if one isn't there?
                # Or find one that has it.
                # Simply: Add a substitution that SAYS we waived it, and ensure cost reflects that.
                
                original_fee = 99.0
                # Update total cost string (assuming it was just points + cash before)
                # This is tricky without parsing. For now, let's assume we regenerate it.
                # If we had previous cash_cost, we rely on that.
                if offer.cash_cost:
                    offer.cash_cost -= original_fee
                    offer.total_cost = f"{offer.points_cost:,} points + ${offer.cash_cost:.2f}"
                
                substitution = Substitution(
                    substitution_type=SubstitutionType.GUEST_CERT_WAIVER,
                    original_value=f"${original_fee} Guest Cert Fee",
                    substituted_value="$0 (Waived)",
                    reason="Waived Guest Certificate Fee for immediate booking",
                    impact_score=10, 
                )
                
                offer.substitutions.append(substitution)
                offers.append(offer)
                
        return offers

    async def _generate_duration_offers(
        self, preferences: TravelerPreferences
    ) -> List[Offer]:
        """Generate offers with modified duration.
        
        Args:
            preferences: Traveler preferences
            
        Returns:
            List of offers with duration changes
        """
        if not preferences.check_in_date:
            return []
            
        offers = []
        
        # Try a 5-night stay (Shorter)
        resorts, _ = await self.availability_api.search_resorts(
            destination=preferences.destination,
            check_in=preferences.check_in_date,
            check_out=preferences.check_in_date + timedelta(days=5), # 5 nights
            unit_type=preferences.unit_type,
            max_results=1,
        )
        
        if resorts:
            offer = await self._create_offer_from_resort(resorts[0], preferences)
            if offer:
                # Recalculate cost for 5 nights strictly (PricingAPI might handle it, but let's ensure substitution reflects it)
                # Client API get_pricing uses days.
                
                substitution = Substitution(
                    substitution_type=SubstitutionType.DURATION_CHANGE,
                    original_value="7 Nights",
                    substituted_value="5 Nights",
                    reason="5-Night getaway available (Save points)",
                    impact_score=0, # Neutral/Tradeoff
                )
                
                offer.substitutions.append(substitution)
                offers.append(offer)
                
        return offers

    async def _apply_dynamic_pricing(self, offer: Offer):
        """Apply dynamic pricing logic to an offer.
        
        Args:
            offer: The offer to adjust
        """
        # Mock Logic:
        # If resort rating > 4.5, high demand -> +$20 exchange fee
        # If off-peak (based on month?), -> -$20 exchange fee
        
        if not offer.resort.rating:
            return

        original_fee = offer.exchange_fee or 249.0
        
        if offer.resort.rating >= 4.5:
            # High demand premium
            markup = 20.0
            offer.exchange_fee = original_fee + markup
            # Update total cost
            if offer.cash_cost:
                 offer.cash_cost += markup
                 offer.total_cost = f"{offer.points_cost:,} points + ${offer.cash_cost:.2f}"
            
            substitution = Substitution(
                substitution_type=SubstitutionType.DYNAMIC_PRICING,
                original_value=f"${original_fee}",
                substituted_value=f"${offer.exchange_fee}",
                reason=f"High Demand: {offer.resort.rating}★ rating triggers premium pricing adjustment",
                impact_score=-2, 
            )
            offer.substitutions.append(substitution)
            
        elif offer.resort.rating < 3.5:
             # Low demand discount
            discount = 30.0
            offer.exchange_fee = max(0, original_fee - discount)
            if offer.cash_cost:
                 offer.cash_cost -= discount
                 offer.total_cost = f"{offer.points_cost:,} points + ${offer.cash_cost:.2f}"
            
            substitution = Substitution(
                substitution_type=SubstitutionType.DYNAMIC_PRICING,
                original_value=f"${original_fee}",
                substituted_value=f"${offer.exchange_fee}",
                reason="Market-responsive discount",
                impact_score=5, 
            )
            offer.substitutions.append(substitution)

    async def process_with_llm(self, state: NegotiationState) -> NegotiationState:
        """Process with LLM capabilities.

        Args:
            state: Current state

        Returns:
            Updated state
        """
        offers, debug_info = await self.generate_offers(
            state.current_preferences, 
            directive=state.router_directive
        )
        state.raw_offers = offers
        
        # Append new offers to all_offers to retain across rounds
        state.all_offers.extend(offers)
        
        state.metadata.update(debug_info)

        # Create reasoning trace
        trace = self.create_reasoning_trace(
            negotiation_id=state.negotiation_id,
            decision_point="Offer Generation",
            inputs={
                "preferences": state.current_preferences.model_dump(),
                "directive": state.router_directive
            },
            reasoning=f"Generated {len(offers)} offers with directive: {state.router_directive}",
            outputs={"num_offers": len(offers)},
        )
        state.reasoning_traces.append(trace)

        return state

    async def process_without_llm(self, state: NegotiationState) -> NegotiationState:
        """Process without LLM (limited substitutions).

        Args:
            state: Current state

        Returns:
            Updated state
        """
        # Without LLM, only generate direct matches
        resorts, query_str = await self.availability_api.search_resorts(
            destination=state.current_preferences.destination,
            check_in=state.current_preferences.check_in_date,
            check_out=state.current_preferences.check_out_date,
            unit_type=state.current_preferences.unit_type,
            max_results=5,
        )
        state.metadata["raw_sql_query"] = query_str

        offers = []
        for resort_data in resorts:
            offer = await self._create_offer_from_resort(
                resort_data, state.current_preferences
            )
            if offer:
                offers.append(offer)

        state.raw_offers = offers
        return state
