# Factor `9c1622b3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`26662550`; explore=`d6dca84c`; inspirations=`8fefb0b8`, `fa22de3e`

## Why this mutation
The factor incorporates macro-regime conditioning by interacting momentum with USDRUB returns, diversifying alpha away from style-crowded momentum. Simultaneously, it uses volatility scaling (via TS_STD) and a reduced DECAYLINEAR window (20) to address poor tail-risk management and improve adaptation to regime shifts.

## Insights used
- strategy_mutation
- threshold_tuning

## Concrete changes from the parent
1. **Macro-conditioned regime tilt; specifically interacting the momentum component with the normalized trend of USDRUB returns.** — Adding macro factors helps differentiate the alpha signal from style-pure momentum, effectively lowering style_max_corr and broadening the signal's information base.
2. **Adaptive smoothing and volatility scaling; reduced DECAYLINEAR smoothing window to 20 and introduced division by TS_STD of returns.** — A 20-day window improves responsiveness to regime shifts (reducing autocorrelation), while volatility scaling dampens high-risk signal entries, thereby improving the tail risk (martin_recency).

