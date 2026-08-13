# Factor `c226c984` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`99d3fc93`; explore=`b105833e`; inspirations=`598c0f6a`, `15127cf0`

## Why this mutation
The previous mechanism suffered from high autocorrelation and low IC due to over-smoothing and ineffective trend-following indicators. This version shifts to an intraday gap-reversal anomaly, incorporating a volatility-adjusted liquidity filter to capture transient pricing inefficiencies.

## Insights used
- The signal has a vanishing IC (RankIC -0.0031) and high autocorrelation (0.954). The current microstructure/volume mechanism is too slow to capture residual alpha. Shift mechanism to higher-frequency intraday gap-reversal anomalies.
- The current wick-based signal is symmetric. Observed results suggest asymmetry; re-orient the wick signal to favor overnight gap reversals, which are more persistent than intraday wick pressure.
- Parkinson volume normalization is currently static (60 bars). Introduce a dynamic scaling factor based on the ratio of current-to-median daily volume to neutralize turnover-driven volatility spikes.

## Concrete changes from the parent
1. **Replaced slow price-volume trend metrics with a high-frequency overnight gap-reversal signal.** — Overnight gaps capture systematic information diffusion that intraday wick pressure fails to resolve; this shift targets persistent anomalies rather than high-noise intraday noise.
2. **Implemented dynamic volatility scaling using a rolling ratio of current vs. median volume.** — Static scaling factors often fail during regime shifts; dynamic normalization allows the factor to auto-adjust to liquidity shocks and turnover-driven volatility spikes.

