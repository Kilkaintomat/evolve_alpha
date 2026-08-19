# Factor `a750ecbe` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`57160801`; explore=`63cc1482`; inspirations=`88afc093`, `e01d99ff`

## Why this mutation
The previous mechanism suffered from excessive signal turnover and low predictive power. By integrating a volume-weighted price pressure metric with an adaptive EMA-based smoothing, we reduce churn and capture meaningful intraday microstructure signals while maintaining structural stability.

## Insights used
- turnover_optimization
- mechanism_diversification
- alpha_decay_adjustment

## Concrete changes from the parent
1. **Replaced simple additive price pressure with a volume-normalized liquidity-adjusted signal.** — Incorporating volume (vwap/volume vs turnover) helps distinguish between noise-driven price moves and significant liquidity-driven shifts, creating a more robust signal than raw price levels.
2. **Increased EMA smoothing window and added a cross-sectional liquidity-weighted constraint.** — Longer smoothing filters out high-frequency noise that causes excessive turnover, directly addressing the high signal_turnover_ann observed in parent strategies.

