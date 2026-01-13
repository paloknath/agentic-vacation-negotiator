# Weight Calculation Optimization

## Problem
`_adjust_weights_with_llm()` was being called **once per offer** because `_get_weights()` was called inside `_calculate_utility_score()`, which processes each offer individually.

For a batch of 5 offers, this meant:
- 5 LLM calls to adjust weights
- All 5 calls returned the same result (weights are preference-based, not offer-specific)
- Unnecessary API calls and latency

## Solution
Moved weight calculation to `score_offers()` method to calculate **once per batch**:

### Before:
```python
async def score_offers(offers, preferences):
    scores = []
    for offer in offers:
        score = await self._calculate_utility_score(offer, preferences)
        # Inside _calculate_utility_score:
        #   weights = await self._get_weights(preferences)  # Called N times!
        scores.append(score)
    return scores
```

### After:
```python
async def score_offers(offers, preferences):
    # Calculate weights ONCE for all offers
    weights = await self._get_weights(preferences)
    
    scores = []
    for offer in offers:
        # Pass pre-calculated weights
        score = await self._calculate_utility_score(offer, preferences, weights)
        scores.append(score)
    return scores
```

## Impact

**Before optimization:**
- 5 offers = 5 LLM calls for weight adjustment
- 10 offers = 10 LLM calls
- Each negotiation round with 5 offers = 5 redundant LLM calls

**After optimization:**
- Any number of offers = 1 LLM call for weight adjustment
- Significant reduction in API costs and latency
- Same results, much more efficient

## Files Changed
- [`valuation_agent.py`](file:///c:/ALOK_LEARNING/RCI%20Agent%20Negotiation/src/agents/valuation_agent.py#L34-L54): Updated `score_offers()` and `_calculate_utility_score()`
