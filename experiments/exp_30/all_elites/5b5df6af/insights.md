# Factor `5b5df6af` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`b65b2140`; explore=`ab9b9cc9`; inspirations=`d0adbe5d`, `8dafca62`

## Why this mutation
I am introducing a liquidity-conditioned reversal mechanism that incorporates Amihud liquidity metrics and intraday range volatility to address the lack of alpha in the VWAP divergence signal. This shifts the focus from simple momentum to microstructure-based idiosyncratic reversal, which is better aligned with the observed needs of the low-turnover, high-precision regime.

## Insights used
- Factor autocorrelation is 0.999, indicating an extremely stagnant ranking. The 60-bar DECAYLINEAR is too heavy, causing the signal to lose predictive power. Reduce decay window to 5-10 bars.
- Divergence (VWAP-Close)/Close as a reversal signal is currently ineffective (RankIC ~ 0). Integrate intraday volatility (high/low range) to condition the signal, as VWAP pressure requires volatility to generate alpha.
- Introduce Amihud liquidity measure (abs_ret / value) as a multiplier to the signal.

## Concrete changes from the parent
1. **Replaced the 60-bar DECAYLINEAR with a 10-bar DECAYLINEAR to improve responsiveness to short-term liquidity anomalies.** — High autocorrelation indicates the signal is too stagnant; reducing the decay window allows the factor to catch transient alpha more effectively while still controlling for turnover costs.
2. **Integrated Amihud liquidity and Parkinson volatility to condition the VWAP divergence signal.** — Conditioning the divergence signal with liquidity and volatility metrics refines the alpha, filtering out noise where VWAP pressure is not statistically meaningful.

