# Factor `06febd39` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8865a0be`; explore=`4b507421`; inspirations=`45f1e0d9`, `8db653dd`

## Why this mutation
The factor currently suffers from high turnover and noise-driven drawdown. I stabilized the signal by replacing the 40-bar smoothing with a 60-bar window to reduce churn, and introduced an Amihud-style liquidity interaction to replace the aggressive abnormal volume scaling, which should mitigate the high MDD and improve signal quality.

## Insights used
- turnover_regularization
- risk_management
- new_mechanism

## Concrete changes from the parent
1. **Increased signal temporal smoothing window from 40 to 60 bars.** — High turnover is a direct penalty to the fitness metric; increasing the decay window slows down factor updates, reducing churn and trading costs while potentially enhancing signal persistence.
2. **Replaced abnormal log-volume scaling with an Amihud-style liquidity-conditioned reversal mechanism.** — Integrating the Amihud ratio (price range / volume) to weight reversal signals captures price-volume interplay more accurately than simple volume logs, reducing sensitivity to liquidity shocks and improving drawdown management.

