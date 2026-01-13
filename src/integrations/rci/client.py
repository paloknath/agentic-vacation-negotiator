"""RCI API client stubs for development."""

from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional
import random
import uuid

from src.config import get_settings
from src.tracing import trace_span, add_span_attributes


class RCIClient:
    """Base RCI API client."""

    def __init__(self, api_key: Optional[str] = None, api_secret: Optional[str] = None):
        """Initialize RCI client.

        Args:
            api_key: RCI API key
            api_secret: RCI API secret
        """
        settings = get_settings()
        self.api_key = api_key or settings.rci_api_key
        self.api_secret = api_secret or settings.rci_api_secret
        self.base_url = settings.rci_api_base_url

    async def _make_request(
        self, endpoint: str, method: str = "GET", data: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Make API request (stubbed).

        Args:
            endpoint: API endpoint
            method: HTTP method
            data: Request data

        Returns:
            Response data
        """
        # Stubbed implementation
        print(f"[STUB] RCI API {method} {endpoint}")
        return {"status": "success", "data": {}}


class AvailabilityAPI(RCIClient):
    """RCI Availability API with database integration."""

    def __init__(self, api_key: Optional[str] = None, api_secret: Optional[str] = None):
        """Initialize API with database session."""
        super().__init__(api_key, api_secret)
        from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
        from sqlalchemy.orm import sessionmaker
        
        settings = get_settings()
        self.engine = create_async_engine(
            settings.database_url,
            echo=False,
            pool_size=20,
            max_overflow=10,
        )
        self.async_session = sessionmaker(
            self.engine, class_=AsyncSession, expire_on_commit=False
        )

    async def search_resorts(
        self,
        destination: Optional[str] = None,
        check_in: Optional[date] = None,
        check_out: Optional[date] = None,
        unit_type: Optional[str] = None,
        resort_ids: Optional[List[str]] = None,
        max_results: int = 20,
    ) -> tuple[List[Dict[str, Any]], str]:
        """Search for available resorts in the database.

        Args:
            destination: Destination location (city, state, or vacation type)
            check_in: Check-in date
            check_out: Check-out date
            unit_type: Unit type (Studio, 1BR, 2BR, 3BR)
            resort_ids: Optional list of resort IDs to filter by
            max_results: Maximum results

        Returns:
            List of available resorts
        """
        with trace_span(
            "RCI.AvailabilityAPI.search_resorts",
            attributes={
                "rci.destination": destination or "",
                "rci.check_in": str(check_in) if check_in else "",
                "rci.check_out": str(check_out) if check_out else "",
                "rci.unit_type": unit_type or "",
                "rci.resort_ids_count": len(resort_ids) if resort_ids else 0,
                "rci.max_results": max_results,
            },
        ):
            from sqlalchemy import select, and_, or_
            from sqlalchemy.orm import selectinload
            from src.models.database import Resort, ResortAvailability
            
            async with self.async_session() as session:
                # US State mapping for better search
                US_STATES = {
                    "alabama": "AL", "alaska": "AK", "arizona": "AZ", "arkansas": "AR", "california": "CA",
                    "colorado": "CO", "connecticut": "CT", "delaware": "DE", "florida": "FL", "georgia": "GA",
                    "hawaii": "HI", "idaho": "ID", "illinois": "IL", "indiana": "IN", "iowa": "IA",
                    "kansas": "KS", "kentucky": "KY", "louisiana": "LA", "maine": "ME", "maryland": "MD",
                    "massachusetts": "MA", "michigan": "MI", "minnesota": "MN", "mississippi": "MS", "missouri": "MO",
                    "montana": "MT", "nebraska": "NE", "nevada": "NV", "new hampshire": "NH", "new jersey": "NJ",
                    "new mexico": "NM", "new york": "NY", "north carolina": "NC", "north dakota": "ND", "ohio": "OH",
                    "oklahoma": "OK", "oregon": "OR", "pennsylvania": "PA", "rhode island": "RI", "south carolina": "SC",
                    "south dakota": "SD", "tennessee": "TN", "texas": "TX", "utah": "UT", "vermont": "VT",
                    "virginia": "VA", "washington": "WA", "west virginia": "WV", "wisconsin": "WI", "wyoming": "WY"
                }

                # Build base query
                query = select(Resort).options(
                    selectinload(Resort.availability),
                    selectinload(Resort.pricing)
                )
                
                filters = []
                
                # Filter by resort_ids if provided (Vector Search Integration)
                if resort_ids:
                    filters.append(Resort.id.in_(resort_ids))
                
                # Filter by destination (city, state, or vacation type)
                if destination:
                    dest_lower = destination.lower()
                    
                    # Check for state name match
                    state_code = US_STATES.get(dest_lower)
                    
                    # Build OR conditions
                    or_conditions = [
                        Resort.city.ilike(f"%{destination}%"),
                        Resort.state.ilike(f"%{destination}%"),
                        Resort.location.ilike(f"%{destination}%"),
                        Resort.vacation_type.ilike(f"%{destination}%"),
                    ]
                    
                    # Add state code match if found
                    if state_code:
                        or_conditions.append(Resort.state.ilike(f"%{state_code}%"))
                    
                    filters.append(or_(*or_conditions))
                
                # Apply filters
                if filters:
                    query = query.where(and_(*filters))
                
                # Execute query
                # Compile query for debug purposes
                compiled_query = query.compile(
                    dialect=self.engine.dialect,
                    compile_kwargs={"literal_binds": True}
                )
                query_str = str(compiled_query)

                result = await session.execute(query)
                resorts = result.scalars().unique().all()
                
                # Filter by availability if dates provided
                if check_in and check_out:
                    available_resorts = []
                    
                    for resort in resorts:
                        # Check if resort has availability for the date range
                        has_availability = await self._check_availability(
                            session, resort.id, check_in, check_out, unit_type
                        )
                        
                        if has_availability:
                            available_resorts.append(resort)
                    
                    resorts = available_resorts
                
                # Convert to dict format
                results = []
                for resort in resorts[:max_results]:
                    result_dict = {
                        "resort_id": resort.id,
                        "name": resort.name,
                        "location": resort.location,
                        "city": resort.city,
                        "state": resort.state,
                        "country": resort.country,
                        "vacation_type": resort.vacation_type,
                        "description": resort.description,
                        "amenities": resort.amenities or [],
                        "features": resort.features or [],
                        "unit_types": resort.unit_types or [],
                        "rating": resort.rating,
                        "images": resort.images or [],
                        "available": True,
                        "latitude": resort.latitude,
                        "longitude": resort.longitude,
                    }
                    
                    # Include check-in and check-out dates if provided
                    if check_in:
                        result_dict["check_in_date"] = check_in
                    if check_out:
                        result_dict["check_out_date"] = check_out
                    
                    results.append(result_dict)
                
                # Add result metrics to span
                add_span_attributes({
                    "rci.results_count": len(results),
                    "rci.total_found": len(resorts),
                })
                
                return results, query_str

    async def _check_availability(
        self,
        session: Any,
        resort_id: str,
        check_in: date,
        check_out: date,
        unit_type: Optional[str] = None,
    ) -> bool:
        """Check if resort has availability for date range.
        
        Args:
            session: Database session
            resort_id: Resort ID
            check_in: Check-in date
            check_out: Check-out date
            unit_type: Optional unit type filter
            
        Returns:
            True if available
        """
        from sqlalchemy import select, and_, or_
        from src.models.database import ResortAvailability
        
        # Convert dates to datetime for comparison
        check_in_dt = datetime.combine(check_in, datetime.min.time())
        check_out_dt = datetime.combine(check_out, datetime.min.time())
        
        # Build query to find availability records that overlap with requested dates
        # An availability record overlaps if:
        # - Its check_in_date <= requested check_in AND its check_out_date >= requested check_out
        # This means the available window completely contains the requested dates
        query = select(ResortAvailability).where(
            and_(
                ResortAvailability.resort_id == resort_id,
                ResortAvailability.check_in_date <= check_in_dt,
                ResortAvailability.check_out_date >= check_out_dt,
                ResortAvailability.is_available == True,
            )
        )
        
        if unit_type:
            query = query.where(ResortAvailability.unit_type == unit_type)
        
        result = await session.execute(query)
        availability = result.scalars().first()
        
        # If we found at least one availability record that covers the entire requested period
        return availability is not None



class PricingAPI(RCIClient):
    """RCI Pricing API with database integration."""

    def __init__(self, api_key: Optional[str] = None, api_secret: Optional[str] = None):
        """Initialize API with database session."""
        super().__init__(api_key, api_secret)
        from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
        from sqlalchemy.orm import sessionmaker
        
        settings = get_settings()
        self.engine = create_async_engine(
            settings.database_url,
            echo=False,
            pool_size=20,
            max_overflow=10,
        )
        self.async_session = sessionmaker(
            self.engine, class_=AsyncSession, expire_on_commit=False
        )

    async def get_pricing(
        self,
        resort_id: str,
        check_in: date,
        check_out: date,
        unit_type: str,
    ) -> Dict[str, Any]:
        """Get pricing for a resort stay from database.

        Args:
            resort_id: Resort ID
            check_in: Check-in date
            check_out: Check-out date
            unit_type: Unit type (Studio, 1BR, 2BR, 3BR)

        Returns:
            Pricing information
        """
        from sqlalchemy import select, and_
        from src.models.database import ResortPricing
        
        async with self.async_session() as session:
            # Convert to datetime for comparison
            check_in_dt = datetime.combine(check_in, datetime.min.time())
            
            # Query for pricing matching the check-in date and unit type
            query = select(ResortPricing).where(
                and_(
                    ResortPricing.resort_id == resort_id,
                    ResortPricing.unit_type == unit_type,
                    ResortPricing.check_in_date == check_in_dt,
                )
            )
            
            result = await session.execute(query)
            pricing = result.scalar_one_or_none()
            
            # If no exact match, try to find closest pricing
            if not pricing:
                # Find any pricing for this resort and unit type
                query = select(ResortPricing).where(
                    and_(
                        ResortPricing.resort_id == resort_id,
                        ResortPricing.unit_type == unit_type,
                    )
                ).limit(1)
                
                result = await session.execute(query)
                pricing = result.scalar_one_or_none()
            
            if not pricing:
                # Return default pricing if nothing found
                num_nights = (check_out - check_in).days
                base_points = {
                    "Studio": 20000,
                    "1BR": 32000,
                    "2BR": 50000,
                    "3BR": 75000,
                }
                
                points = base_points.get(unit_type, 32000) * num_nights // 7
                exchange_fee = 249.00
                guest_certificate_fee = 99.00
                
                return {
                    "resort_id": resort_id,
                    "points_cost": points,
                    "exchange_fee": exchange_fee,
                    "guest_certificate_fee": guest_certificate_fee,
                    "total_cash": round(exchange_fee + guest_certificate_fee, 2),
                    "total_cost": points + exchange_fee + guest_certificate_fee,
                    "currency": "USD",
                    "season": "standard",
                }
            
            # Calculate actual costs based on stay duration
            num_nights = (check_out - check_in).days
            stored_nights = pricing.num_nights
            
            # Adjust points if different duration
            if num_nights != stored_nights:
                points_cost = int(pricing.points_cost * num_nights / stored_nights)
            else:
                points_cost = pricing.points_cost
            
            total_cash = pricing.exchange_fee + pricing.guest_certificate_fee
            total_cost = points_cost + total_cash
            
            return {
                "resort_id": resort_id,
                "points_cost": points_cost,
                "exchange_fee": pricing.exchange_fee,
                "guest_certificate_fee": pricing.guest_certificate_fee,
                "total_cash": round(total_cash, 2),
                "total_cost": round(total_cost, 2),
                "currency": "USD",
                "season": pricing.season,
                "num_nights": num_nights,
            }


class PointsAPI(RCIClient):
    """RCI Points API (stubbed)."""

    async def get_balance(self, member_id: str) -> Dict[str, Any]:
        """Get member points balance.

        Args:
            member_id: Member ID

        Returns:
            Points balance information
        """
        print(f"[STUB] Getting points balance for {member_id}")

        return {
            "member_id": member_id,
            "points_balance": random.randint(50000, 200000),
            "points_expiring_soon": random.randint(0, 20000),
            "expiration_date": str(date.today() + timedelta(days=180)),
        }

    async def calculate_conversion(
        self, points: int, conversion_type: str = "points_to_cash"
    ) -> Dict[str, Any]:
        """Calculate points to cash conversion.

        Args:
            points: Number of points
            conversion_type: Conversion direction

        Returns:
            Conversion information
        """
        print(f"[STUB] Calculating conversion: {points} points")

        # Stub conversion rate: 1000 points = $10
        if conversion_type == "points_to_cash":
            cash_value = points / 100
        else:
            cash_value = points * 100

        return {
            "points": points,
            "cash_value": round(cash_value, 2),
            "conversion_rate": 0.01,
            "conversion_type": conversion_type,
        }


class BookingAPI(RCIClient):
    """RCI Booking API (stubbed)."""

    async def create_booking(
        self,
        resort_id: str,
        check_in: date,
        check_out: date,
        unit_type: str,
        member_id: str,
        payment_method: str = "points",
    ) -> Dict[str, Any]:
        """Create a booking.

        Args:
            resort_id: Resort ID
            check_in: Check-in date
            check_out: Check-out date
            unit_type: Unit type
            member_id: Member ID
            payment_method: Payment method

        Returns:
            Booking confirmation
        """
        print(f"[STUB] Creating booking for {resort_id}")

        confirmation_number = f"RCI{random.randint(100000, 999999)}"

        return {
            "booking_id": str(uuid.uuid4()),
            "confirmation_number": confirmation_number,
            "status": "confirmed",
            "resort_id": resort_id,
            "check_in": str(check_in),
            "check_out": str(check_out),
            "unit_type": unit_type,
            "member_id": member_id,
            "created_at": datetime.utcnow().isoformat(),
        }

    async def cancel_booking(self, booking_id: str) -> Dict[str, Any]:
        """Cancel a booking.

        Args:
            booking_id: Booking ID

        Returns:
            Cancellation confirmation
        """
        print(f"[STUB] Cancelling booking {booking_id}")

        return {
            "booking_id": booking_id,
            "status": "cancelled",
            "refund_amount": random.uniform(100, 300),
            "cancelled_at": datetime.utcnow().isoformat(),
        }


# Convenience functions
def get_availability_api() -> AvailabilityAPI:
    """Get AvailabilityAPI instance."""
    return AvailabilityAPI()


def get_pricing_api() -> PricingAPI:
    """Get PricingAPI instance."""
    return PricingAPI()


def get_points_api() -> PointsAPI:
    """Get PointsAPI instance."""
    return PointsAPI()


def get_booking_api() -> BookingAPI:
    """Get BookingAPI instance."""
    return BookingAPI()
