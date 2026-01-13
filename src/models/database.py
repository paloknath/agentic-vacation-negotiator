"""SQLAlchemy database models."""

from datetime import datetime
from typing import Optional

from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, JSON, ForeignKey, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class Traveler(Base):
    """Traveler model."""

    __tablename__ = "travelers"

    id = Column(String(36), primary_key=True)
    email = Column(String(255), unique=True, nullable=True)
    name = Column(String(255), nullable=True)
    preferences = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    negotiations = relationship("Negotiation", back_populates="traveler")
    feedback = relationship("Feedback", back_populates="traveler")


class Resort(Base):
    """Resort model."""

    __tablename__ = "resorts"

    id = Column(String(36), primary_key=True)
    name = Column(String(255), nullable=False)
    location = Column(String(255), nullable=False)
    country = Column(String(100), nullable=False)
    state = Column(String(50), nullable=True)  # US state
    city = Column(String(100), nullable=True)  # City name
    latitude = Column(Float, nullable=True)  # Geographic coordinates
    longitude = Column(Float, nullable=True)
    description = Column(Text, nullable=True)
    amenities = Column(JSON, nullable=True)
    features = Column(JSON, nullable=True)  # Additional features
    unit_types = Column(JSON, nullable=True)
    vacation_type = Column(String(50), nullable=True)
    rating = Column(Float, nullable=True)
    images = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    offers = relationship("Offer", back_populates="resort")
    availability = relationship("ResortAvailability", back_populates="resort")
    pricing = relationship("ResortPricing", back_populates="resort")


class Negotiation(Base):
    """Negotiation model."""

    __tablename__ = "negotiations"

    id = Column(String(36), primary_key=True)
    traveler_id = Column(String(36), ForeignKey("travelers.id"), nullable=False)
    status = Column(String(50), nullable=False)
    current_round = Column(Integer, default=0)
    max_rounds = Column(Integer, default=5)
    
    # Preferences
    original_preferences = Column(JSON, nullable=False)
    current_preferences = Column(JSON, nullable=False)
    
    # Results
    selected_offer_id = Column(String(36), ForeignKey("offers.id"), nullable=True)
    converged = Column(Boolean, default=False)
    utility_delta = Column(Float, nullable=True)
    
    # Metadata
    llm_enabled = Column(Boolean, default=True)
    error_message = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    # Relationships
    traveler = relationship("Traveler", back_populates="negotiations")
    offers = relationship("Offer", back_populates="negotiation", foreign_keys="Offer.negotiation_id")
    selected_offer = relationship("Offer", foreign_keys=[selected_offer_id], post_update=True)
    reasoning_traces = relationship("ReasoningTrace", back_populates="negotiation")


class Offer(Base):
    """Offer model."""

    __tablename__ = "offers"

    id = Column(String(36), primary_key=True)
    negotiation_id = Column(String(36), ForeignKey("negotiations.id"), nullable=False)
    resort_id = Column(String(36), ForeignKey("resorts.id"), nullable=False)
    
    # Dates
    check_in_date = Column(DateTime, nullable=False)
    check_out_date = Column(DateTime, nullable=False)
    num_nights = Column(Integer, nullable=False)
    
    # Pricing
    unit_type = Column(String(50), nullable=False)
    points_cost = Column(Integer, nullable=True)
    cash_cost = Column(Float, nullable=True)
    exchange_fee = Column(Float, nullable=True)
    total_cost = Column(Float, nullable=False)
    
    # Status
    availability_confirmed = Column(Boolean, default=False)
    rank = Column(Integer, nullable=True)
    utility_score = Column(Float, nullable=True)
    
    # Substitutions and perks
    substitutions = Column(JSON, nullable=True)
    perks = Column(JSON, nullable=True)
    
    # Metadata
    offer_metadata = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    negotiation = relationship("Negotiation", back_populates="offers", foreign_keys=[negotiation_id])
    resort = relationship("Resort", back_populates="offers")


class ReasoningTrace(Base):
    """Reasoning trace model for audit."""

    __tablename__ = "reasoning_traces"

    id = Column(String(36), primary_key=True)
    negotiation_id = Column(String(36), ForeignKey("negotiations.id"), nullable=False)
    agent_name = Column(String(100), nullable=False)
    decision_point = Column(String(255), nullable=False)
    
    # Content
    inputs = Column(JSON, nullable=True)
    reasoning = Column(Text, nullable=False)
    outputs = Column(JSON, nullable=True)
    
    # Metadata
    llm_used = Column(Boolean, default=False)
    timestamp = Column(DateTime, default=datetime.utcnow)

    # Relationships
    negotiation = relationship("Negotiation", back_populates="reasoning_traces")


class ResortAvailability(Base):
    """Resort availability model."""

    __tablename__ = "resort_availability"

    id = Column(String(36), primary_key=True)
    resort_id = Column(String(36), ForeignKey("resorts.id"), nullable=False)
    unit_type = Column(String(50), nullable=False)  # Studio, 1BR, 2BR, 3BR
    check_in_date = Column(DateTime, nullable=False)  # Check-in date
    check_out_date = Column(DateTime, nullable=False)  # Check-out date
    max_occupancy = Column(Integer, nullable=False)  # Number of guests
    is_available = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    resort = relationship("Resort", back_populates="availability")



class ResortPricing(Base):
    """Resort pricing model."""

    __tablename__ = "resort_pricing"

    id = Column(String(36), primary_key=True)
    resort_id = Column(String(36), ForeignKey("resorts.id"), nullable=False)
    unit_type = Column(String(50), nullable=False)  # Studio, 1BR, 2BR, 3BR
    check_in_date = Column(DateTime, nullable=False)
    num_nights = Column(Integer, nullable=False, default=7)  # Typically weekly stays
    points_cost = Column(Integer, nullable=False)  # RCI points required
    exchange_fee = Column(Float, nullable=False)  # Cash fee in USD
    guest_certificate_fee = Column(Float, default=0.0)  # Optional fee
    season = Column(String(20), nullable=True)  # peak, standard, off-peak
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    resort = relationship("Resort", back_populates="pricing")


class Feedback(Base):
    """Feedback model for learning."""

    __tablename__ = "feedback"

    id = Column(String(36), primary_key=True)
    traveler_id = Column(String(36), ForeignKey("travelers.id"), nullable=False)
    negotiation_id = Column(String(36), nullable=True)
    
    # Feedback content
    rating = Column(Integer, nullable=True)  # 1-5
    comment = Column(Text, nullable=True)
    feedback_type = Column(String(50), nullable=True)  # "offer", "explanation", "overall"
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    traveler = relationship("Traveler", back_populates="feedback")
