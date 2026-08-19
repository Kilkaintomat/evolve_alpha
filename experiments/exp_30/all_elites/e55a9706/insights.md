# Factor `e55a9706` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`dc22626e`; explore=`9cbed0db`; inspirations=`88a25a35`, `3d70a220`

## Why this mutation
I have replaced the slow, momentum-heavy SMA(20) mechanism with a microstructure-focused alpha that combines relative VWAP pricing and volume-weighted reversal. This approach addresses the high signal turnover and style crowding identified in the lineage while capturing faster intraday alpha components.

## Insights used
- High factor_autocorr_raw (0.996) and signal_turnover_ann (185.6) indicate excessive smoothing.
- Current mechanism relies on 20-bar momentum (SMA(ret20)). High signal turnover (272.4) and extreme autocorrelation (0.994) indicate stale, redundant momentum signaling.
- Introduce intraday volatility, such as Parkinson range or volume-price divergence, to capture faster alpha components that do not rely on slow momentum.

## Concrete changes from the parent
1. **Replaced momentum-based SMA with a microstructure divergence factor using relative VWAP and volume-weighted returns.** — The previous momentum signal was too slow and crowded, causing high turnover and low IC. By switching to relative price-to-VWAP metrics, the factor now captures intraday mean-reversion and liquidity-driven price discovery, which is more robust and less correlated with standard momentum.
2. **Introduced intraday range-based volatility scaling to normalize signal impact.** — Scaling by the high-low range (Parkinson-like) ensures the signal is more sensitive during volatile, high-conviction periods and dampens noise during stagnant sessions, improving the risk-adjusted performance.

