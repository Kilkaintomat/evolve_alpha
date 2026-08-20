# Factor `0dd7e336` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`ab0124d8`; explore=`3c3e19e4`; inspirations=`2b694a72`, `e8f33d81`

## Why this mutation
I am combining microstructure-based abnormal volume analysis with a new Parkinson volatility normalization to capture intraday noise more effectively. By replacing the static 30-day EMA with a 90-day DECAYLINEAR, I aim to lower signal turnover while maintaining the persistence required for the long-only book.

## Insights used
- The signal_turnover_ann (22.0) is too high, leading to significant fitness penalty. Increase the window of DECAYLINEAR from 40 to 80-100 to reduce turnover while maintaining rank autocorrelation.
- The martin_recency (-3.380) is poor, indicating inconsistent performance. Introduce a volatility-scaling term using Parkinson range vol (high/low) instead of just ret std to better capture drawdown risks.
- Current price_div uses a 20-day EMA. The low RankIC (0.0090) suggests short-term noise is dominating. Replace static EMA with a dynamic regime indicator based on USDRUB or Brent trends.

## Concrete changes from the parent
1. **Replaced static EMA-smoothing with DECAYLINEAR(90) for higher persistence and lower signal turnover.** — Increasing the decay window directly addresses the high turnover penalty by smoothing the signal, reducing the frequency of rank re-shuffles in the long-only book.
2. **Introduced Parkinson range normalization (High/Low) as a volatility guard instead of return standard deviation.** — Parkinson volatility captures intraday range dynamics better than return standard deviation, allowing the factor to better penalize stocks with unstable path quality or excessive intraday volatility.
3. **Incorporated a simple USDRUB rate-of-change sign as a regime multiplier to modulate alpha strength.** — Adding macro-context provides a regime-conditional tilt, helping the signal differentiate between liquidity flow regimes sensitive to currency-driven market volatility.

