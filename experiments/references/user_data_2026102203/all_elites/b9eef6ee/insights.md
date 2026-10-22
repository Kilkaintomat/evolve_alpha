# Factor `b9eef6ee` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`f3eb8cd3`; explore=`ba2ddd11`

## Why this mutation
The current factors rely on saturated price-momentum and simple volatility signals. I am replacing these with a microstructure-based VWAP-deviation mechanism, which captures price-to-fair-value inefficiency, and conditioning it on turnover to ensure signal quality. This approach addresses the high correlation with canonical styles by focusing on intra-day liquidity frictions.

## Insights used
- Current low-volatility mechanism (40-day std) is a style clone (style_max_corr 0.962). Replace with a price-volume interplay or liquidity-based anomaly to reduce style correlation and improve mechanism novelty.
- The factor utilizes raw returns, ignoring microstructure. Replace with liquidity-conditioned reversal using Amihud (abs(ret)/value) or volume-weighted price deviations (close/vwap) to capture microstructure frictions rather than pure price momentum.

## Concrete changes from the parent
1. **Implemented a VWAP-based mean reversion factor that measures the deviation of the closing price from the volume-weighted average price (VWAP).** — VWAP deviations indicate transient supply/demand imbalances. By looking at the spread between 'close' and 'vwap', we capture short-term liquidity stress that often leads to mean reversion, providing a mechanism that is distinct from simple return-based reversal or vol-based styles.
2. **Added a volume-weighted normalization to the signal to ensure that the factor magnitude is scaled by the importance of the liquidity event.** — Scaling the price deviation by volume ensures that larger trades drive the signal more than low-volume noise, improving the robustness of the factor against idiosyncratic price spikes.

