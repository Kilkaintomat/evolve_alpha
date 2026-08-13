# Factor `c796c1b7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`eac8043b`; explore=`a701c9bd`; inspirations=`9da8676b`, `1d7473c6`

## Why this mutation
I am addressing the high turnover problem identified in the lineage by increasing the decay windows from (5/60) to (20/120) and introducing a volume-weighted anomaly to capture liquidity-based feedback loops. This combination aims to preserve the existing microstructure signal while significantly reducing churn and turnover-related penalties.

## Insights used
- turnover_optimization: Signal turnover (114.5) is high, driving a 0.286 regularizer penalty. The current dual-decay (5/60) is too fast. Increase decay windows (e.g., 20/120) to smooth rankings and reduce trading costs.
- mechanism_expansion: Current mechanism relies on price-VWAP divergence. Introduce a volume-weighted anomaly (e.g., VWAP/close * volume turnover) to capture liquidity-based feedback loops that are not yet explored.

## Concrete changes from the parent
1. **Increased decay windows in the dual-decay smoothing mechanism from (5, 60) to (20, 120).** — The original short-term decay (5 bars) was too reactive to intraday volatility, causing excessive signal churn. Expanding these windows significantly slows down turnover, better aligning with the target autocorr objective.
2. **Added a volume-weighted price anomaly term (VWAP/Close * Turnover Ratio).** — Incorporating volume turnover helps capture liquidity-based feedback loops. This adds a structural component to the signal that is more persistent than raw price-VWAP divergence, improving signal quality.

