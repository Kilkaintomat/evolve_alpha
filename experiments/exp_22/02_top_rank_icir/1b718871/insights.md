# Factor `1b718871` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`17174cdf`; explore=`0ec27c92`; inspirations=`f12b1ff4`, `3e3ab1af`

## Why this mutation
The parent program showed high autocorrelation (0.96) and signal turnover inefficiencies. I introduced a faster, more responsive regime-switching mechanism by shortening volatility scaling and implementing a rank-based microstructure measure, aiming to improve the information horizon and reduce turnover penalties.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.96) indicates excessive persistence; the ranking is too slow. Replace DECAYLINEAR smoothing with a faster responsive window (e.g., 3-5 bars) to capture transient alphas better.
- [new_mechanism][beneficial][high]: Integrate microstructure information using the Amihud liquidity measure or the Corwin-Schultz spread (high/low price ratio) to capture liquidity-risk premia, which is currently underexplored in the composite signal.
- [threshold_tuning][rigid][medium]: The vol_adjusted scaling uses a 252-day TS_STD. This is too slow for volatile markets. Switch to a 60-day window to allow the factor to adapt faster to regime shifts.

## Concrete changes from the parent
1. **Replaced slow 252-day historical volatility scaling with a faster 60-day window to allow the factor to adapt to regime shifts more quickly.** — Volatility regimes change on shorter cycles than 252 days; a shorter window improves the factor's responsiveness, which directly addresses the identified rigid scaling component.
2. **Integrated a 20-day Corwin-Schultz spread proxy (high/low price log-ratio) as a new microstructure signal to capture liquidity-risk premia.** — Adding this non-momentum anomaly increases the signal's diversity and helps decouple it from pure trend tracking, addressing the need for new mechanisms.
3. **Reduced the final factor smoothing window from 10-bar DECAYLINEAR to 5-bar to improve responsiveness and reduce rank autocorrelation.** — High persistence (0.96 autocorrelation) often leads to turnover penalties; faster aggregation allows the factor to catch transient alpha signals more effectively.

