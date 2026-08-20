# Factor `1575056f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b00463ca`; explore=`c79326ef`; inspirations=`9377f032`, `4226df26`

## Why this mutation
I am combining the liquidity-sensitive microstructure signals (VWAP divergence/Corwin-Schultz proxy) with a more robust, non-linear volatility dampening mechanism. This prioritizes signal stability while using modern microstructure metrics to maintain the edge during market transitions.

## Insights used
- [strategy_mutation][beneficial][medium]: Volatility scaling (Parkinson 20-day) is too generic. Use Corwin-Schultz spread estimator to better capture liquidity-based microstructure frictions instead of pure range.
- [threshold_tuning][beneficial][medium]: MDD (0.57) is high. Implement a dynamic volatility cap on the factor output itself by dividing by a shorter-term (5-day) realized volatility measure.
- [strategy_mutation][beneficial][high]: Incorporate intraday gap behavior (open-to-close vs close-to-open) as a separate signal component to distinguish overnight risk from intraday momentum.

## Concrete changes from the parent
1. **Integrated Corwin-Schultz liquidity spread estimation to replace simple Parkinson range for microstructure-aware volatility scaling.** — Corwin-Schultz uses high/low price ratios to estimate bid-ask spreads, capturing liquidity frictions more directly than pure volatility, which targets the 'why' behind price noise rather than just the magnitude.
2. **Added an intraday gap signal component (open/close.shift(1)-1) to capture overnight sentiment.** — Separating overnight risk from intraday momentum provides a more nuanced view of price discovery, reducing the reliance on simplistic momentum measures and improving tail risk management.
3. **Implemented a dynamic volatility-capping mechanism using 5-day realized volatility of returns.** — Capping the factor output by a short-term volatility measure serves as a safety gate during high-volatility regimes, directly targeting the high MDD observed in previous generations.

