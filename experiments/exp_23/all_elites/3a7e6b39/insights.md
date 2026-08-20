# Factor `3a7e6b39` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a872e1c4`; explore=`52e7dc4c`; inspirations=`da5d1f4b`, `b5ca8251`

## Why this mutation
The factor's high turnover is addressed by replacing the aggressive 12-day EMA smoothing with a more persistent 21-day trend signal. Additionally, I introduced path quality (trend R^2) to provide a structural filter for momentum, reducing style crowding and improving signal validity.

## Insights used
- [strategy_mutation][harmful][high]: The factor has high autocorrelation (0.954) and turnover (52.2). The EMA(12) smoothing is overly aggressive, causing high churn. Replace EMA with a slower adaptive moving average to reduce turnover.
- [strategy_mutation][beneficial][high]: The momentum component uses a 60-bar window. This is redundant with existing style-crowded momentum factors. Introduce a path-quality metric like trend R^2 or rolling Calmar to filter momentum signal validity.

## Concrete changes from the parent
1. **Replaced short-term EMA smoothing with a longer 21-bar decay; specifically changed EMA(12) to DECAYLINEAR(..., 21).** — This reduces the high signal churn and turnover noted in the lineage while maintaining sufficient responsiveness for mid-frequency alpha.
2. **Integrated a path-quality filter using trend R^2 to gate the momentum component; specifically used RSQUARE_T(ret, 60).** — Filtering momentum by trend consistency (R^2) ensures that the momentum signal is only acted upon when prices show a stable, well-defined trend, reducing noise and improving signal fitness.

