# Factor `4529c748` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1f604913`; explore=`4732c9ea`; inspirations=`1ed12cfa`, `a0fe1db4`

## Why this mutation
This mechanism integrates microstructure-based liquidity signals (Amihud) with mean-reversion anomalies (intraday pressure) to address high style correlation and improve rank consistency. It replaces rigid long-horizon smoothing with multi-horizon decay to better capture recent information while controlling turnover.

## Insights used
- turnover_optimization: The turnover regularizer is high due to signal churn. Replacing EMA smoothing with a decay-linear approach might reduce lag while maintaining similar turnover profiles.
- microstructure_bias: The intraday pressure component (close/vwap) is highly predictive. Consider amplifying its weight (currently 0.4) relative to the overnight gap to improve RankIC.
- mechanism_design: Include Amihud liquidity measure as a cross-sectional dampener. Currently, the signal ignores liquidity-adjusted risk, causing potential slippage in the beta-neutral book.

## Concrete changes from the parent
1. **Integrated Amihud-style liquidity impact measure as a cross-sectional dampener.** — Adding a liquidity-based penalty (Amihud) helps avoid illiquid names that suffer high slippage in a beta-neutral book, improving execution quality and reducing style crowding.
2. **Replaced EMA smoothing with DECAYLINEAR to balance signal responsiveness with turnover control.** — EMA smoothing often introduces excessive lag that degrades RankIC; DECAYLINEAR provides a more responsive filter that retains recent signal strength while curbing turnover.
3. **Amplified the weight of intraday pressure (relative to overnight gap) and introduced non-linear scaling.** — Amplifying the intraday pressure component focuses the signal on the microstructure-driven mean reversion that has historically outperformed in these market environments.

