// TypeScript types matching backend API models

export enum NegotiationStatus {
    INITIATED = 'initiated',
    QUERYING_RCI = 'querying_rci',
    GENERATING_OFFERS = 'generating_offers',
    EVALUATING_OFFERS = 'evaluating_offers',
    AWAITING_TRAVELER = 'awaiting_traveler',
    COUNTER_ROUND = 'counter_round',
    CONFIRMED = 'confirmed',
    SETTLED = 'settled',
    FAILED = 'failed',
    CANCELLED = 'cancelled',
}

export enum SubstitutionType {
    DATE_SHIFT = 'date_shift',
    DESTINATION_SIMILAR = 'destination_similar',
    UNIT_UPGRADE = 'unit_upgrade',
    UNIT_DOWNGRADE = 'unit_downgrade',
    POINTS_TO_CASH = 'points_to_cash',
    CASH_TO_POINTS = 'cash_to_points',
    PERK_BUNDLE = 'perk_bundle',
    DURATION_CHANGE = 'duration_change',
    DYNAMIC_PRICING = 'dynamic_pricing',
}

export interface TravelerPreferences {
    traveler_id: string;
    destination?: string;
    destination_flexible: boolean;
    check_in_date?: string;
    check_out_date?: string;
    date_flexibility_days: number;
    num_guests: number;
    unit_type?: string;
    amenities_preferred: string[];
    max_budget_points?: number;
    max_budget_cash?: number;
    vacation_type?: string;
    special_requests?: string;
    raw_request?: string;
}

export interface ResortInfo {
    resort_id: string;
    name: string;
    location: string;
    country: string;
    description?: string;
    amenities: string[];
    unit_types: string[];
    rating?: number;
    images: string[];
}

export interface Substitution {
    substitution_type: SubstitutionType;
    original_value: any;
    substituted_value: any;
    reason: string;
    impact_score: number;
}

export interface Offer {
    offer_id: string;
    resort: ResortInfo;
    check_in_date: string;
    check_out_date: string;
    unit_type: string;
    num_nights: number;
    points_cost?: number;
    cash_cost?: number;
    exchange_fee?: number;
    total_cost: string;
    availability_confirmed: boolean;
    substitutions: Substitution[];
    perks: string[];
    metadata: Record<string, any>;
}

export interface UtilityScore {
    offer_id: string;
    total_score: number;
    component_scores: Record<string, number>;
    penalties: Record<string, number>;
    bonuses: Record<string, number>;
    explanation?: string;
}

export interface RankedOffer {
    rank: number;
    offer: Offer;
    utility_score: UtilityScore;
}

export interface ReasoningTrace {
    trace_id: string;
    negotiation_id: string;
    timestamp: string;
    agent_name: string;
    decision_point: string;
    inputs: Record<string, any>;
    reasoning: string;
    outputs: Record<string, any>;
    llm_used: boolean;
}

export interface NegotiationResponse {
    negotiation_id: string;
    status: NegotiationStatus;
    current_round: number;
    max_rounds: number;
    offers: RankedOffer[];
    reasoning?: string;
    next_actions: string[];
    metadata: Record<string, any>;
}

export interface CounterOffer {
    negotiation_id: string;
    feedback?: string;
    rejected_offer_ids: string[];
    adjusted_preferences?: TravelerPreferences;
}

export interface NegotiationConfirmation {
    negotiation_id: string;
    selected_offer_id: string;
    traveler_id: string;
}

export interface BookingResult {
    booking_id: string;
    confirmation_number: string;
    status: string;
    resort: string;
    check_in: string;
    check_out: string;
    total_cost: number;
    message: string;
}

// Chat message types for UI
export interface ChatMessage {
    id: string;
    type: 'user' | 'agent' | 'system';
    content: string;
    timestamp: Date;
    offers?: RankedOffer[];
    status?: NegotiationStatus;
    metadata?: Record<string, any>;
}
