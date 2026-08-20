# Factor `d6de442e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`30496885`; explore=`0f78026e`; inspirations=`e143a3de`, `d147b395`

## Why this mutation
The current signal suffers from high signal turnover penalty and poor beta-neutral alignment. By replacing the 120-day persistent decay with a more responsive 40-day window and introducing a volume-price divergence filter (Amihud-based), we address the crowding and turnover issues while improving the core alpha mechanism.

## Insights used
- [strategy_mutation][harmful][high]: Replace the 120-day DECAYLINEAR with a shorter horizon
- [turnover_tuning][beneficial][medium]: Reducing the persistence of the raw_signal will decrease the turnover_reg penalty
- [mechanism_expansion][neutral][high]: Incorporating relative volume (turnover / median turnover) as a multiplier

## Concrete changes from the parent
1. **Shortened the signal decay horizon from 120 days to 40 days.** — This increases signal responsiveness to recent market movements, directly addressing the high autocorrelation (0.991) and reducing the turnover penalty by allowing the factor to adapt faster to regime shifts.
2. **Integrated a relative volume multiplier using a 60-day median turnover baseline.** — Normalizing the signal by relative volume helps identify high-conviction moves where price changes are supported by abnormal trading activity, filtering out noise-driven price fluctuations.
3. **Adjusted the beta-residual window to a more responsive 60-day horizon.** — A 252-day estimation window is too slow for current regime adaptations; a 60-day window captures current market beta dynamics more effectively, improving idiosyncratic alpha isolation.

