# Factor `214b20ca` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`63cc1482`; explore=`e01d99ff`; inspirations=`88afc093`, `57160801`

## Why this mutation
The factor currently suffers from high turnover and noise due to raw volume division and lack of volatility-adjusted filtering. By replacing raw turnover normalization with a ranking-based liquidity filter and adding an EMA-based decay to stabilize ranks, I reduce churn while shifting the mechanism toward structural liquidity premiums.

## Insights used
- The 60-bar window for returns and correlation is too long for alpha discovery in the MOEX intraday grid. Shorten the lookback window to 20-30 bars to capture more responsive intraday-scale anomalies.
- Signal turnover is 553.0, far exceeding the efficient threshold of ~10x. The 60-bar TS_MEAN is failing to constrain churn. Introduce DECAYLINEAR or EMA to smooth ranking weights.
- The overnight gap signal is a simple return. Replace with an interaction term between the gap and the trailing 252-bar volatility to filter out high-volatility lottery stocks.

## Concrete changes from the parent
1. **Replaced high-volatility division (1/turnover) with a ranked liquidity measure and incorporated a 252-bar volatility-adjusted overnight gap.** — Raw division by turnover in the parent was causing extreme rank noise and sensitivity to low-liquidity spikes; switching to a rank-based liquidity metric ensures stable cross-sectional positioning, while scaling gaps by inverse volatility filters out lottery-like behavior.
2. **Reduced lookback windows from 60 to 20 bars and applied 20-bar EMA smoothing to the final factor.** — Shortening the window improves responsiveness to intraday-scale anomalies (addressing the rigid 60-bar constraint), while EMA smoothing directly addresses the excessive turnover (553.0) observed in the lineage.

