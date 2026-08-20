# Factor `43aadb52` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`17461277`; explore=`fcb96177`; inspirations=`9c560247`, `8a0e856e`

## Why this mutation
I introduced a new 'Volume-Price Divergence' mechanism to capture exhaustion points, replacing the redundant microstructure proxy, while refining the signal responsiveness using a shorter 60-day window for trend and liquidity anomalies. These changes balance the need for regime-sensitive alpha with lower rank autocorrelation to address the high turnover regularizer penalty.

## Insights used
- Introduce a new mechanism: 'Volume-Price Divergence'. Correlate ADV-normalized turnover with price moves to identify exhaustion points, replacing or augmenting the current simple CS_spread microstructure proxy.
- The signal has high factor_autocorr_raw (0.957) and high turnover_reg (0.139). Reduce DECAYLINEAR persistence window or increase signal variance to lower autocorrelation and improve fitness net of turnover.
- Amihud_diverg uses a 60-day mean. Given the high turnover, shifting this to a shorter rolling window (e.g., 20d) may capture liquidity shocks better and reduce the lag in signal response.

## Concrete changes from the parent
1. **Implemented a Volume-Price Divergence component to detect price exhaustion, replacing the static Corwin-Schultz spread proxy.** — Volume-price divergence (using rank correlation between turnover and price changes) provides a more structural signal for exhaustion than microstructure frictions, helping lower style correlation.
2. **Reduced lookback windows for Amihud liquidity divergence and trend components from 60d to 20d, while shortening DECAYLINEAR smoothing.** — Shorter windows mitigate signal lag, allowing the ranking to reflect current market regimes more quickly. This helps reduce the high autocorrelation (0.957) noted in the lineage, improving net fitness after turnover costs.

