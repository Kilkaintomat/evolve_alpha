# Factor `eb086e5c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a0fe1db4`; explore=`76236a91`; inspirations=`0e39c4f6`, `92e952aa`

## Why this mutation
This mutation targets the excessive signal autocorrelation (0.965) and negative martin_recency (-0.499) observed in Parent 2. By incorporating a volume-price correlation component to diversify the mechanism and shortening the EMA span to increase sensitivity to recent information, we aim to improve recency-weighted returns and break style correlation crowding.

## Insights used
- High factor_autocorr_raw (0.965) and signal_turnover_ann (27.8) suggest excessive smoothing via 80-bar EMA; reduce EMA span to 20-40 to capture alpha faster and improve recency ICIR.
- Style_max_corr (0.732) is high, indicating proximity to existing momentum/liquidity factors; incorporate cross-sectional volume-price correlation (e.g., CORR(ret, volume, 20)) to diversify the mechanism.
- Introduce a lead-lag mechanism by incorporating lagged market moves: CORR(ret, mkt_ret.shift(1), 20) as an additional component to the raw signal to exploit structural information diffusion.

## Concrete changes from the parent
1. **Reduced EMA smoothing span from 80 to 30 bars to increase signal responsiveness and capture sharper regime transitions.** — High autocorrelation indicates the signal is too slow. Reducing the span targets the identified bottleneck in recency-based metrics like martin_recency.
2. **Added a volume-price correlation component (CORR(ret, volume, 20)) and a market lead-lag component (CORR(ret, mkt_ret.shift(1), 20)) to the raw signal composite.** — These additions diversify the factor from a simple momentum/liquidity strategy toward microstructure-based information diffusion, addressing style correlation crowding.

