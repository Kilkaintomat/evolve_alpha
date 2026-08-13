# Factor `f6c1823b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6f82a140`; explore=`25e6b831`; inspirations=`64d429af`, `ae10a3b0`

## Why this mutation
The factor utilizes an exploration of microstructure-liquidity interplay by incorporating Corwin-Schultz spread signals and overnight gap anomalies, which are distinct from the saturated momentum styles found in the lineage. By replacing the brittle residual momentum with a liquidity-adjusted idiosyncratic return proxy and smoothing with a responsive 20-day decay, the mechanism targets both higher recency and lower turnover.

## Insights used
- The factor relies on idiosyncratic momentum (REGBETA window 60). Current style_max_corr=0.769 indicates high overlap with existing momentum archives. Shift mechanism to price-volume interactions like abnormal volume or VWAP-close divergence to lower correlation.
- Factor autocorrelation (0.939) is very slow, leading to high turnover regularizer (0.101). Reducing the DECAYLINEAR window from 60 to 20-30 could increase recency responsiveness and improve the martin_recency (-0.8).
- Introduce a term comparing (open/close) vs (close/prev_close) to capture overnight information diffusion, which is a structural anomaly distinct from simple momentum.

## Concrete changes from the parent
1. **Integration of Corwin-Schultz spread as a liquidity-friction penalty, replacing simple residual momentum with a volatility-weighted idiosyncratic return.** — This reduces correlation with standard momentum factors (style_max_corr) and improves risk-adjusted returns by filtering for stocks with deteriorating liquidity spreads.
2. **Shortened the signal smoothing (DECAYLINEAR) window from 60 to 25 days and added an overnight gap factor (open/close) relative to daily returns.** — This increases responsiveness to recent market regimes (improving martin_recency) and captures overnight information leakage distinct from intraday trends.

