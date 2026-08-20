# Factor `399d5e65` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b88f83eb`; explore=`4dff1208`; inspirations=`1ede1b1d`, `7456990f`

## Why this mutation
The current factor suffers from high style correlation and inconsistent Martin ratio performance. I have introduced a Corwin-Schultz spread proxy to capture microstructure frictions more robustly than simple Amihud, and integrated a volatility-normalization step with a shorter beta estimation to improve regime-adaptive consistency while keeping the turnover stable.

## Insights used
- The liquidity filter (liquidity_damp) uses a simple Amihud inverse. Incorporate a Corwin-Schultz spread estimate to better capture microstructure frictions that are less correlated with simple returns.
- The martin_recency (-3.591) is poor, indicating inconsistent returns across time. Introduce a volatility-normalization step (e.g., divide by trailing 20-day volatility) to improve risk-adjusted consistency.
- The 252-day REGBETA window is standard. Evaluate a sensitivity shift to a shorter 126-day rolling window to better capture regime changes in market beta exposure.

## Concrete changes from the parent
1. **Replaced simple Amihud liquidity weighting with a Corwin-Schultz spread proxy for better microstructure sensitivity.** — Simple Amihud measures return per ruble, but spread estimates (High/Low log-ratio based) provide a cleaner measure of liquidity-related friction, reducing correlation with pure momentum.
2. **Integrated volatility normalization using 20-day volatility to smooth signal performance across regimes.** — Normalizing the signal by trailing volatility prevents high-volatility periods from dominating the rank distribution, addressing the poor Martin ratio and improving consistency.
3. **Reduced REGBETA estimation window from 252 to 126 days.** — A shorter beta window allows the factor to adapt more quickly to changing market regimes, improving the accuracy of idiosyncratic residualization in volatile periods.

