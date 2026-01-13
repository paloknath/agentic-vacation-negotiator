# Router Feedback Integration

## Overview
Implemented a feedback loop where the router's directive from one negotiation round is passed to the strategy selection LLM in the next round, enabling smarter strategy choices.

## How It Works

### Round 1: Initial Attempt
1. User requests: "Anniversary in Wyoming mid March"
2. ResortAgent generates offers
3. Router evaluates: Score = 60/100 (too low)
4. **Router decides:** "refine" with directive: "Try flexible dates and nearby resorts"

### Round 2: Informed Retry
1. Router's directive is passed to `_select_strategies()`
2. LLM prompt now includes:
   ```
   PREVIOUS ROUND FEEDBACK:
   The negotiation router analyzed the last offers and suggested: 
   "Try flexible dates and nearby resorts"
   
   IMPORTANT: Prioritize strategies that align with this feedback.
   ```
3. LLM selects strategies: `["date", "similar", "unit"]` (aligned with feedback)
4. ResortAgent generates better offers using these strategies

## Implementation

### Updated Method Signature
```python
async def _select_strategies(
    self, 
    preferences: TravelerPreferences, 
    directive: Optional[str] = None  # NEW: Router feedback
) -> List[str]:
```

### Enhanced Prompt
The LLM now receives:
- User's original request
- Traveler preferences
- **Router's feedback from previous round** (if available)
- Available strategies
- Guidelines for selection

### Example Flow

**Router Directive:**
> "Shift to flexible dates and nearby resorts—try early March or late April, and search within 2–3 hours of Wyoming instead of in-state."

**LLM Response:**
```json
["date", "similar", "duration"]
```

The LLM intelligently prioritizes:
- `date`: Flexible dates (matches "early March or late April")
- `similar`: Nearby resorts (matches "within 2-3 hours")
- `duration`: Shorter stays (additional flexibility)

## Benefits

1. **Learning from Failures**: Each round learns from what didn't work
2. **Targeted Improvements**: Strategies align with router's analysis
3. **Faster Convergence**: Better offers in fewer rounds
4. **Smarter Substitutions**: Context-aware strategy selection

## Files Changed
- [`resort_agent.py`](file:///c:/ALOK_LEARNING/RCI%20Agent%20Negotiation/src/agents/resort_agent.py#L142-L200): Updated `_select_strategies()` and `_generate_substitution_offers()`
