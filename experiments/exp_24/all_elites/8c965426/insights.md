# Factor `8c965426` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`87d2968f`; explore=`05fa2dc1`; inspirations=`a7163fc5`, `12c77f86`

## Why this mutation
The current price-volume correlation mechanism is stagnant and lacks predictive power (RankIC ~0). I am replacing this with a multi-factor approach that integrates intraday microstructure (VWAP divergence) and volatility-adjusted returns, while removing the redundant and noisy turnover filter to improve signal quality.

## Insights used
- The current factor uses TS_MEAN of turnover as a weight, which is redundant given the harness already selects the top 50 liquid names. Remove this filter to reduce signal noise.
- Factor autocorrelation is 0.963, creating high turnover (36.6). Switch to a shorter window for TS_CORR (e.g., 5-10 days) to increase signal sensitivity and reduce reliance on overly stale price-volume relationships.
- Introduce intraday price-volume divergence by comparing VWAP to the close price, or use Parkinson volatility (high/low range) to replace the simple open-volume correlation for better risk-adjustment.

## Concrete changes from the parent
1. **Replaced static liquidity-weighted volume correlation with a risk-adjusted VWAP-divergence and return-reversal multi-factor signal.** — The previous turnover-mean filter was redundant and the correlation signal was stale. A VWAP-divergence signal captures short-term price discovery pressure, which is a known robust microstructure anomaly.
2. **Added Parkinson-range volatility (high/low) as a denominator to scale signals by intraday risk.** — Volatility-scaling ensures the signal is not dominated by high-beta, high-noise names, improving the Martin recency and sortino ratio.

