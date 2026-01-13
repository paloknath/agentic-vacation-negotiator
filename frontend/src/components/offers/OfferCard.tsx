import React from 'react';
import type { RankedOffer, ResortInfo } from '../../types';
import { Card } from '../common/Card';
import { Button } from '../common/Button';
import { format } from 'date-fns';
import './OfferCard.css';
import { SubstitutionBadge } from './SubstitutionBadge';

interface OfferCardProps {
    rankedOffer: RankedOffer;
    onSelect: (offerId: string) => void;
    onViewDetails: (offerId: string) => void;
    onPivot?: (resort: ResortInfo) => void;
}

export const OfferCard: React.FC<OfferCardProps> = ({
    rankedOffer,
    onSelect,
    onViewDetails,
    onPivot,
}) => {
    const { rank, offer, utility_score } = rankedOffer;
    const [mixPercentage, setMixPercentage] = React.useState(20);

    // Calculate dynamic prices based on mix percentage if applicable
    const pointsToCashSub = offer.substitutions?.find(s => s.substitution_type === 'points_to_cash');
    const isPointsToCash = !!pointsToCashSub;

    // Resolve true base values (before substitution was applied)
    // The offer object contains values AFTER the initial 20% substitution.
    // We need to reconstruct the original "100% Points" state to apply the slider correctly.
    let trueTotalPoints = offer.points_cost || 0;
    let trueBaseCash = offer.cash_cost || 0;

    if (isPointsToCash && pointsToCashSub?.original_value) {
        // Parse original points from "XXXX points" string
        const originalPointsMatch = String(pointsToCashSub.original_value).match(/(\d+)/);
        if (originalPointsMatch) {
            const originalPoints = parseInt(originalPointsMatch[1], 10);

            // If parsed successfully, this is our 100% points baseline
            if (!isNaN(originalPoints)) {
                trueTotalPoints = originalPoints;

                // Reverse calculate the cash added for the *current* substitution
                // Current Offer Points = Original - CurrentReduction
                // CurrentReduction = Original - Current Offer Points
                const currentReduction = trueTotalPoints - (offer.points_cost || 0);
                const currentCashAdded = currentReduction * 0.02;

                // Base Cash = Current Offer Cash - Cash from Points
                trueBaseCash = (offer.cash_cost || 0) - currentCashAdded;
                // Clamp to 0 just in case floating point weirdness
                if (trueBaseCash < 0) trueBaseCash = 0;
            }
        }
    }

    // Derived values based on Slider Mix
    // mixPercentage is "Cash Portion" of the points gap. 
    // Wait, the slider says "20% Cash". Usually means "Pay 20% of the points value in cash".
    const pointsReduction = isPointsToCash ? Math.round(trueTotalPoints * (mixPercentage / 100)) : 0;
    const cashRequired = Math.round(pointsReduction * 0.02);

    const displayedPoints = isPointsToCash ? trueTotalPoints - pointsReduction : (offer.points_cost || 0);
    const displayedCash = isPointsToCash ? trueBaseCash + cashRequired : (offer.cash_cost || 0);

    // Construct displayed total string
    // If customized, rebuild string. Else use original string.
    const displayedTotal = isPointsToCash
        ? `${displayedPoints.toLocaleString()} points + $${displayedCash.toLocaleString()}`
        : offer.total_cost;

    const formatDate = (dateStr: string) => {
        try {
            return format(new Date(dateStr), 'MMM d, yyyy');
        } catch {
            return dateStr;
        }
    };

    const formatSubstitutionValue = (val: any): string => {
        if (typeof val === 'number') {
            return Math.round(val).toLocaleString();
        }
        if (typeof val === 'string') {
            // Check for currency format like "$123.456"
            if (val.startsWith('$')) {
                const num = parseFloat(val.replace('$', ''));
                if (!isNaN(num)) {
                    return `$${Math.round(num).toLocaleString()}`;
                }
            }
            // Check for points format like "123.456 points" is rare but possible
        }
        return String(val);
    };

    return (
        <Card className="offer-card" glass hover>
            <div className="offer-rank">#{rank}</div>

            <div className="offer-header">
                <h3 className="offer-resort-name">{offer.resort.name}</h3>
                <div className="offer-location">
                    📍 {offer.resort.location}, {offer.resort.country}
                </div>
                {offer.resort.rating && (
                    <div className="offer-rating">
                        ⭐ {offer.resort.rating.toFixed(1)}
                    </div>
                )}
            </div>

            <div className="offer-dates">
                <div className="date-item">
                    <span className="date-label">Check-in</span>
                    <span className="date-value">{formatDate(offer.check_in_date)}</span>
                </div>
                <div className="date-separator">→</div>
                <div className="date-item">
                    <span className="date-label">Check-out</span>
                    <span className="date-value">{formatDate(offer.check_out_date)}</span>
                </div>
            </div>

            <div className="offer-details">
                <div className="detail-item">
                    <span className="detail-icon">🏠</span>
                    <span>{offer.unit_type}</span>
                </div>
                <div className="detail-item">
                    <span className="detail-icon">🌙</span>
                    <span>{offer.num_nights} nights</span>
                </div>
            </div>

            {offer.resort.amenities && offer.resort.amenities.length > 0 && (
                <div className="offer-amenities">
                    {offer.resort.amenities.slice(0, 3).map((amenity: string, idx: number) => (
                        <span key={idx} className="amenity-badge">
                            {amenity}
                        </span>
                    ))}
                    {offer.resort.amenities.length > 3 && (
                        <span className="amenity-badge">+{offer.resort.amenities.length - 3} more</span>
                    )}
                </div>
            )}

            {offer.substitutions && offer.substitutions.length > 0 && (
                <div className="offer-substitutions">
                    <div className="substitution-header">Substitutions:</div>
                    {offer.substitutions.map((sub, idx) => (
                        <div key={idx} className="substitution-item">
                            <div className="substitution-header-row">
                                <SubstitutionBadge type={sub.substitution_type} />
                                {sub.substitution_type === 'destination_similar' && onPivot && (
                                    <Button
                                        variant="outline"
                                        size="sm"
                                        className="pivot-button"
                                        onClick={() => onPivot(offer.resort)}
                                        style={{ marginLeft: 'auto', fontSize: '0.7rem', padding: '2px 8px', height: 'auto' }}
                                    >
                                        See Units at this Resort
                                    </Button>
                                )}
                            </div>

                            {sub.reason && <div className="substitution-reason">{sub.reason}</div>}

                            {(sub.original_value !== undefined || sub.substituted_value !== undefined) && (
                                <div className="substitution-comparison">
                                    {sub.original_value !== undefined && (
                                        <span className="value-original">
                                            {formatSubstitutionValue(sub.original_value)}
                                        </span>
                                    )}
                                    {sub.original_value !== undefined && sub.substituted_value !== undefined && (
                                        <span className="value-arrow">→</span>
                                    )}
                                    {sub.substituted_value !== undefined && (
                                        <span className="value-substituted">
                                            {formatSubstitutionValue(sub.substituted_value)}
                                        </span>
                                    )}
                                </div>
                            )}

                            {sub.substitution_type === 'points_to_cash' && (
                                <div className="customization-section">
                                    <div className="customization-header">
                                        <span>Customize Mix</span>
                                        <span className="mix-value">{mixPercentage}% Cash</span>
                                    </div>
                                    <input
                                        type="range"
                                        min="10"
                                        max="50"
                                        step="5"
                                        value={mixPercentage}
                                        onChange={(e) => setMixPercentage(Number(e.target.value))}
                                        className="mix-slider"
                                    />
                                    <div className="mix-labels">
                                        <span>More Points</span>
                                        <span>More Cash</span>
                                    </div>
                                </div>
                            )}
                        </div>
                    ))}
                </div>
            )}

            <div className="offer-pricing">
                <div className="price-main">
                    {(displayedPoints > 0) && (
                        <div className="price-item">
                            <span className="price-value">{displayedPoints.toLocaleString()}</span>
                            <span className="price-label">points</span>
                        </div>
                    )}
                    {(displayedCash > 0) && (
                        <div className="price-item">
                            <span className="price-value">${displayedCash.toLocaleString()}</span>
                            <span className="price-label">cash</span>
                            {offer.exchange_fee && (displayedCash - offer.exchange_fee > 1) && !isPointsToCash && (
                                <div className="price-subtext" style={{ fontSize: '0.7em', color: '#666', marginTop: '2px' }}>
                                    (incl. ${Math.round(displayedCash - offer.exchange_fee)} fees)
                                </div>
                            )}
                        </div>
                    )}
                </div>
                <div className="price-total">
                    Total: <strong>{displayedTotal}</strong>
                </div>
            </div>

            <div className="offer-score">
                <div className="score-label">Match Score</div>
                <div className="score-bar">
                    <div
                        className="score-fill"
                        style={{ width: `${Math.min(utility_score.total_score, 100)}%` }}
                    ></div>
                </div>
                <div className="score-value">{utility_score.total_score.toFixed(0)}%</div>
            </div>

            <div className="offer-actions">
                <Button variant="outline" size="sm" onClick={() => onViewDetails(offer.offer_id)}>
                    View Details
                </Button>
                <Button variant="primary" size="sm" onClick={() => onSelect(offer.offer_id)}>
                    Select This Resort
                </Button>
            </div>
        </Card>
    );
};
