# Factor `107474c9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8890559a`; explore=`d32b8de0`; inspirations=`43c3d133`, `e90a4649`

## Why this mutation
The refined strategy enhances stability by replacing high-churn signal components with slower, fundamental proxies like dividend yield growth, while introducing a macro-tilt via Brent-oil trends to address regime dependency. The reduction in turnover and the introduction of a more stable microstructure-volatility metric (Corwin-Schultz proxy) aim to improve recency-weighted Martin ratio and reduce signal noise.

## Insights used
- The signal_turnover_ann is 55.8, causing a 0.139 drag on fitness. Increase DECAYLINEAR windows from 120 to 250 to reduce churn and improve rank_icir.
- The regime_adjustment via FX volatility shows poor recency performance (martin_recency: -2.877). Replace USDRUB volatility with brent-oil price trend as a macro-conditioned tilt.
- Parkinson volatility (120-day) is ineffective for scaling. Use Corwin-Schultz spread estimation from high/low to capture microstructure-driven risk adjustments.

## Concrete changes from the parent
1. **Increased DECAYLINEAR windows for core signal components from 120 to 250 bars.** — Longer decay windows provide stronger persistence and reduce cross-sectional rank churn, directly addressing the high turnover regularizer penalty which currently suppresses fitness.
2. **Replaced USDRUB-volatility based regime scaling with a Brent-oil price trend macro-tilt.** — Brent-linked alpha provides a structural macro-condition for the MOEX universe that is more predictive of regime shifts than FX volatility, improving the factor's recency-weighted metrics.
3. **Introduced Corwin-Schultz spread estimation using daily high/low prices as a risk scaling mechanism.** — Microstructure-based spread estimation offers a more robust measure of transaction risk and liquidity than raw Parkinson volatility, leading to better risk-adjusted RankIC.

