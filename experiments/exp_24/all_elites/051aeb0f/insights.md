# Factor `051aeb0f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`61e7879c`; explore=`71c8d924`; inspirations=`b5d31997`, `0d6ac053`

## Why this mutation
The current signal suffers from excessive turnover and low autocorrelation due to aggressive momentum speed and disjointed windows. I introduced a cross-sectional lead-lag term (CORR(ret, mkt.shift(1))) to capture information diffusion delays and aligned the smoothing windows (EMA 60, Decay 126) to enforce persistent trend assumptions. This replaces the fragile high-frequency momentum with a more robust, regime-aligned mechanism.

## Insights used
- [strategy_mutation][harmful][high]: The signal has high turnover (221.5) and low autocorrelation (0.22). The current mechanism relies on fast momentum. Transition to a slower, decay-based signal to reduce transaction costs and improve risk-adjusted fitness.
- [strategy_mutation][beneficial][high]: Introduce a cross-sectional lead-lag mechanism using the correlation between individual stock returns and lagging market moves (CORR(ret, mkt.shift(1), 60)). This exploits information diffusion delays which are not currently captured.
- [parameter_optimization][rigid][medium]: Trend consistency (RSQUARE_T(60)) and signal smoothing (EMA 60 / DECAYLINEAR 126) are disjoint. Align these windows to enforce consistent persistence assumptions, as the current decay is too aggressive relative to trend consistency windows.

## Concrete changes from the parent
1. **Implemented a cross-sectional lead-lag alpha factor using trailing correlation between individual returns and lagged market returns.** — This exploits the well-documented phenomenon of information diffusion delay (lead-lag effect), where individual stocks react with a delay to market-wide information. This introduces a structural, persistent alpha source distinct from simple price momentum.
2. **Aligned smoothing windows (EMA 60, DECAYLINEAR 120) with the trend consistency filter (RSQUARE_T 60).** — Disjoint windows create temporal mismatches in signal persistence. Aligning these windows enforces a consistent view of the investment horizon (approx. 3 months), reducing signal noise and churn, which directly addresses the high turnover penalty.

