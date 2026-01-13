import React, { useState, useRef, useEffect } from 'react';
import type { ChatMessage, NegotiationResponse, RankedOffer } from '../../types';
import { MessageBubble } from './MessageBubble';
import { MessageInput } from './MessageInput';
import { TypingIndicator } from './TypingIndicator';
import { OfferCard } from '../offers/OfferCard';
import { LoadingSpinner } from '../common/LoadingSpinner';
import { negotiationService } from '../../services/negotiationService';
import { smartMixSort } from '../../utils/offerUtils';
import { DebugPanel } from './DebugPanel';
import './ChatInterface.css';

const TRAVELER_ID = 'user-' + Date.now(); // Simple traveler ID for demo

export const ChatInterface: React.FC = () => {
    const [messages, setMessages] = useState<ChatMessage[]>([
        {
            id: '1',
            type: 'agent',
            content: '👋 Welcome to RCI Agent Negotiation! Tell me about your dream vacation and I\'ll help you find the perfect resort.',
            timestamp: new Date(),
        },
    ]);
    const [isTyping, setIsTyping] = useState(false);
    const [currentNegotiationId, setCurrentNegotiationId] = useState<string | null>(null);
    const [currentOffers, setCurrentOffers] = useState<RankedOffer[]>([]);
    const [error, setError] = useState<string | null>(null);

    const messagesEndRef = useRef<HTMLDivElement>(null);

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    };

    useEffect(() => {
        scrollToBottom();
    }, [messages, isTyping]);

    const addMessage = (message: Omit<ChatMessage, 'id' | 'timestamp'>) => {
        const newMessage: ChatMessage = {
            ...message,
            id: Date.now().toString(),
            timestamp: new Date(),
        };
        setMessages((prev) => [...prev, newMessage]);
    };

    const handleSendMessage = async (content: string) => {
        // Add user message
        addMessage({
            type: 'user',
            content,
        });

        setIsTyping(true);
        setError(null);

        try {
            // Start negotiation with natural language
            const response: NegotiationResponse = await negotiationService.startNegotiationNatural(
                TRAVELER_ID,
                content
            );

            setCurrentNegotiationId(response.negotiation_id);
            const sortedOffers = smartMixSort(response.offers);
            setCurrentOffers(sortedOffers);

            // Add agent response
            const agentMessage = response.reasoning ||
                `Great! I found ${response.offers.length} resorts that match your preferences. Here are my top recommendations:`;

            addMessage({
                type: 'agent',
                content: agentMessage,
                offers: sortedOffers,
                status: response.status,
                metadata: response.metadata,
            });

        } catch (err: any) {
            console.error('Error starting negotiation:', err);
            const errorMessage = err.response?.data?.detail || 'Sorry, I encountered an error. Please try again.';
            setError(errorMessage);
            addMessage({
                type: 'agent',
                content: `❌ ${errorMessage}`,
            });
        } finally {
            setIsTyping(false);
        }
    };

    const handleSelectOffer = async (offerId: string) => {
        if (!currentNegotiationId) return;

        setIsTyping(true);

        try {
            const booking = await negotiationService.confirmSelection(
                currentNegotiationId,
                offerId,
                TRAVELER_ID
            );

            addMessage({
                type: 'agent',
                content: `🎉 ${booking.message}\n\nConfirmation Number: **${booking.confirmation_number}**\n\nResort: ${booking.resort}\nCheck-in: ${booking.check_in}\nCheck-out: ${booking.check_out}\nTotal Cost: $${booking.total_cost.toLocaleString()}`,
            });

            setCurrentOffers([]);
            setCurrentNegotiationId(null);

        } catch (err: any) {
            console.error('Error confirming selection:', err);
            addMessage({
                type: 'agent',
                content: '❌ Sorry, there was an error confirming your booking. Please try again.',
            });
        } finally {
            setIsTyping(false);
        }
    };

    const handleViewDetails = (offerId: string) => {
        const offer = currentOffers.find((o) => o.offer.offer_id === offerId);
        if (offer) {
            const details = `
**${offer.offer.resort.name}**

📍 ${offer.offer.resort.location}, ${offer.offer.resort.country}
${offer.offer.resort.description || ''}

**Unit:** ${offer.offer.unit_type}
**Nights:** ${offer.offer.num_nights}
**Total Cost:** $${offer.offer.total_cost.toLocaleString()}

**Amenities:** ${offer.offer.resort.amenities.join(', ')}
      `.trim();

            addMessage({
                type: 'agent',
                content: details,
            });
        }
    };

    const handlePivot = async (resort: any) => {
        setIsTyping(true);
        setError(null);

        // Notify user of the pivot action
        addMessage({
            type: 'user',
            content: `Show me all available units at ${resort.name}.`,
        });

        try {
            // Construct preferences for the specific resort pivot
            // We focus on the destination/resort location and reset unit type
            const preferences: any = {
                traveler_id: TRAVELER_ID,
                destination: resort.location, // Or resort.name if we want to be very specific
                destination_flexible: false,
                // We don't have original dates here easily without state, so we might need to rely on defaults 
                // or if the backend can handle partial prefs.
                // For now, let's assume backend needs some defaults.
                date_flexibility_days: 3,
                num_guests: 2,
                amenities_preferred: [],
                // CRITICALLY: Reset unit type implied by omitting it or explicit null if interface allowed
            };

            const response: NegotiationResponse = await negotiationService.startNegotiation(preferences);

            setCurrentNegotiationId(response.negotiation_id);
            const sortedOffers = smartMixSort(response.offers);
            setCurrentOffers(sortedOffers);

            const agentMessage = response.reasoning ||
                `I've updated the search to focus on ${resort.name}. Here are the available units:`;

            addMessage({
                type: 'agent',
                content: agentMessage,
                offers: sortedOffers,
                status: response.status,
                metadata: response.metadata,
            });

        } catch (err: any) {
            console.error('Error pivoting search:', err);
            const errorMessage = err.response?.data?.detail || 'Sorry, I could not load units for this resort.';
            setError(errorMessage);
            addMessage({
                type: 'agent',
                content: `❌ ${errorMessage}`,
            });
        } finally {
            setIsTyping(false);
        }
    };

    return (
        <div className="chat-interface">
            <div className="chat-header glass">
                <h1 className="chat-title gradient-text">RCI Agent Negotiation</h1>
                <p className="chat-subtitle">AI-Powered Timeshare Exchange Assistant</p>
            </div>

            <div className="chat-messages">
                {messages.map((message) => (
                    <div key={message.id}>
                        <MessageBubble message={message} />
                        {message.offers && message.offers.length > 0 && (
                            <div className="offers-grid">
                                {message.offers.map((rankedOffer) => (
                                    <OfferCard
                                        key={rankedOffer.offer.offer_id}
                                        rankedOffer={rankedOffer}
                                        onSelect={handleSelectOffer}
                                        onViewDetails={handleViewDetails}
                                        onPivot={handlePivot}
                                    />
                                ))}
                            </div>
                        )}
                        {message.metadata?.raw_sql_query && (
                            <DebugPanel
                                rawSql={message.metadata.raw_sql_query}
                                offers={message.offers}
                            />
                        )}
                    </div>
                ))}

                {isTyping && <TypingIndicator />}

                <div ref={messagesEndRef} />
            </div>

            <div className="chat-input-container">
                <MessageInput
                    onSend={handleSendMessage}
                    disabled={isTyping}
                    placeholder="Describe your ideal vacation (e.g., 'Beach resort in Mexico for 2 weeks in July')"
                />
            </div>
        </div >
    );
};
