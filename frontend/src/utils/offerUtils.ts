
import type { RankedOffer } from '../types';

/**
 * Sorts offers using the "Smart Mix" logic.
 * 
 * Rules:
 * 1. Exact Matches (empty substitutions) come first.
 * 2. Remaining offers sorted by total impact_score (descending).
 *    - High positive scores (e.g. upgrades) > Low/Negative scores (e.g. date shifts).
 * 
 * @param offers List of ranked offers to sort
 * @returns Sorted list of ranked offers
 */
export const smartMixSort = (offers: RankedOffer[]): RankedOffer[] => {
    return [...offers].sort((a, b) => {
        const offerA = a.offer;
        const offerB = b.offer;

        const aIsExact = !offerA.substitutions || offerA.substitutions.length === 0;
        const bIsExact = !offerB.substitutions || offerB.substitutions.length === 0;

        // Rule 1: Exact matches first
        if (aIsExact && !bIsExact) return -1;
        if (!aIsExact && bIsExact) return 1;

        // If both are exact matches, keep original order (rank)
        if (aIsExact && bIsExact) return a.rank - b.rank;

        // Rule 2: Sort by impact score (descending)
        const aScore = offerA.substitutions?.reduce((sum, sub) => sum + (sub.impact_score || 0), 0) || 0;
        const bScore = offerB.substitutions?.reduce((sum, sub) => sum + (sub.impact_score || 0), 0) || 0;

        // If scores are different, sort by score descending
        if (aScore !== bScore) {
            return bScore - aScore;
        }

        // Fallback: Maintain original rank
        return a.rank - b.rank;
    });
};
