# Factor `86155640` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bee5edcc`; explore=`45637f83`; inspirations=`41b2adb7`, `33439000`

## Why this mutation
I am introducing a gap-based overnight momentum component to capture non-trading hour information, while strengthening the liquidity penalty to reduce churn-related turnover costs. The use of a non-linear Parkinson volatility gate further aids in consistency across regimes, directly addressing the martin_recency issues.

## Insights used
- [turnover_reduction]
- [strategy_mutation]
- [mechanism_expansion]

## Concrete changes from the parent
1. **Integrated an overnight gap component (Open / Close_prev - 1) to capture non-trading hour sentiment.** — Overnight returns in MOEX contain distinct information premiums often ignored by pure intraday momentum; this adds a new alpha source.
2. **Upgraded Parkinson volatility gate to a non-linear power transform (power of 2) for sharper vol-dampening.** — High volatility names often lead to poor tail performance; non-linear scaling effectively suppresses these before they contribute to drawdowns.
3. **Expanded the Amihud liquidity penalty window from 20 to 60 days.** — Aligning the liquidity penalty window with the harness's 60-day liquid universe definition reduces signals for assets that remain persistently illiquid.

