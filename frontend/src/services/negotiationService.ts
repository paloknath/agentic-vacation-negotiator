import apiClient from './api';
import type {
    NegotiationResponse,
    CounterOffer,
    BookingResult,
    TravelerPreferences,
} from '../types';

export const negotiationService = {
    /**
     * Start a new negotiation from natural language request
     */
    async startNegotiationNatural(
        travelerId: string,
        request: string
    ): Promise<NegotiationResponse> {
        const response = await apiClient.post('/api/v1/negotiations/natural', {
            traveler_id: travelerId,
            request,
        });
        return response.data;
    },

    /**
     * Start a new negotiation with structured preferences
     */
    async startNegotiation(
        preferences: TravelerPreferences
    ): Promise<NegotiationResponse> {
        const response = await apiClient.post('/api/v1/negotiations', {
            preferences,
        });
        return response.data;
    },

    /**
     * Get current negotiation status
     */
    async getNegotiation(negotiationId: string): Promise<NegotiationResponse> {
        const response = await apiClient.get(`/api/v1/negotiations/${negotiationId}`);
        return response.data;
    },

    /**
     * Submit a counter-offer
     */
    async submitCounterOffer(
        negotiationId: string,
        counterOffer: CounterOffer
    ): Promise<NegotiationResponse> {
        const response = await apiClient.post(
            `/api/v1/negotiations/${negotiationId}/counter`,
            counterOffer
        );
        return response.data;
    },

    /**
     * Confirm offer selection and create booking
     */
    async confirmSelection(
        negotiationId: string,
        selectedOfferId: string,
        travelerId: string
    ): Promise<BookingResult> {
        const response = await apiClient.post(
            `/api/v1/negotiations/${negotiationId}/confirm`,
            {
                negotiation_id: negotiationId,
                selected_offer_id: selectedOfferId,
                traveler_id: travelerId,
            }
        );
        return response.data;
    },

    /**
     * Get detailed explanation for negotiation
     */
    async getExplanation(negotiationId: string): Promise<any> {
        const response = await apiClient.get(
            `/api/v1/negotiations/${negotiationId}/explanation`
        );
        return response.data;
    },

    /**
     * Check API health
     */
    async checkHealth(): Promise<any> {
        const response = await apiClient.get('/health');
        return response.data;
    },
};
