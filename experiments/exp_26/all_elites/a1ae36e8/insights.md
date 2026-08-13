# Factor `a1ae36e8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`766924ba`; explore=`ad3e7366`; inspirations=`08b9a653`, `edb3723a`

## Why this mutation
The current alpha suffers from high turnover and style correlation due to excessive reliance on EMA-smoothed price-volume blends. By replacing standard EMA momentum with a volatility-adjusted microstructure pressure gauge and introducing a liquidity-constrained macro regime gate, this mutation targets structural microstructure anomalies while maintaining cross-sectional stability.

## Insights used
- style_diversification
- ineffective_signal
- microstructure_focus

## Concrete changes from the parent
1. **Replaced standard EMA momentum with a volatility-normalized VWAP-close pressure gauge.** — Standard momentum is prone to high turnover and style-crowding. Normalizing by Parkinson range volatility ensures the signal captures microstructure friction rather than pure trend, improving stability and diversification.
2. **Implemented regime-contingent weighting using macro trend volatility.** — Blunt regime gating via simple ratios often fails during volatility spikes. Scaling signal intensity by macro trend stability ensures the strategy remains adaptive to regime changes.

