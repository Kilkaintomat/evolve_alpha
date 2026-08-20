# Factor `6b03fa05` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8f6d4011`; explore=`f2eadeff`; inspirations=`729483c5`, `8c23c086`

## Why this mutation
The signal was suffering from excessive churn and volatility-induced noise, as evidenced by high signal turnover and poor Martin recency. I introduced a trend-relative volatility scaling and extended the momentum lookback, balancing the need for alpha capture with execution stability.

## Insights used
- turnover_reduction
- volatility_scaling
- microstructure_mechanism

## Concrete changes from the parent
1. **Extended the momentum trend lookback and synced liquidity filtering window to 120 days.** — Increasing the lookback reduces the influence of daily price noise, stabilizing the ranking and reducing turnover, which is critical for lowering execution costs.
2. **Replaced double-application of vol_gate with a single, trend-relative volatility scaling mechanism.** — Over-dampening in low-vol regimes was eroding alpha; normalizing by a 120-day trend-relative metric ensures risk is scaled proportionally without sacrificing gain.
3. **Integrated 'turnover' (volume/shares) as a conditioning weight for the micro-reversion signal.** — Micro-reversion signals are more reliable when confirmed by abnormal turnover, as this indicates liquidity-driven price displacement rather than mere noise.

