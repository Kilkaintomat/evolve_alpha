# Factor `e143a3de` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3922b5de`; explore=`8a2b5977`; inspirations=`adc74e75`, `6d5f1d44`

## Why this mutation
The existing strategy relies on a simple volume-to-volatility ratio, leading to high style correlation (style_max_corr=0.814) and poor beta-neutral performance. By incorporating Parkinson range volatility (High-Low) and a beta-residual correction, we introduce a more structural microstructure anomaly that is less correlated with pure return momentum.

## Insights used
- strategy_mutation: Factor uses volume-to-volatility ratio, but it is currently highly correlated with style anchors (style_max_corr=0.814). Shift mechanism to non-linear volume-price interaction like price range (High-Low) scaled by volume.
- mechanism_expansion: Current signal relies on basic volatility (TS_STD). Incorporate Parkinson range vol (High/Low) or intraday gap data (Open vs Close) to capture microstructure inefficiencies instead of raw return variance.
- policy_bias: The negative b2_net_pnl suggests the factor has poor neutral performance. Introduce a beta-residual correction using REGBETA(ret, mkt_ret, 252) to orthogonalize the signal against market moves.

## Concrete changes from the parent
1. **Replaced simple return-based volatility with the Parkinson range estimator (High/Low) to capture intraday microstructure noise.** — Parkinson volatility is a more robust indicator of intraday price range compared to standard deviation of closes, which helps differentiate between high-volatility regimes and genuine liquidity-driven frictions.
2. **Introduced beta-residualization using a 252-day rolling OLS (REGBETA) to isolate idiosyncratic alpha.** — Neutralizing against the market (mkt_ret) directly addresses the poor performance in the beta-neutral book (b2_net_pnl) and reduces correlation with macro/market-wide style factors.

