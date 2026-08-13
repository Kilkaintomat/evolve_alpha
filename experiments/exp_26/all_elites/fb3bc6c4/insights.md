# Factor `fb3bc6c4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6ac45ba5`; explore=`edb3723a`; inspirations=`08b9a653`, `ad3e7366`

## Why this mutation
This mutation preserves the structural alpha components while addressing the high-turnover weakness of the previous generation. By introducing a decay-weighted cross-sectional ranking (RANK) and volatility-adjusted momentum, I aim to improve recency-weighted Sharpe while strictly controlling for turnover costs through aggressive smoothing.

## Insights used
- The signal turnover (18.8) is high relative to the slow-churn target (<10x). Use stronger smoothing or longer decay windows on the composite signal to reduce turnover costs.
- Style correlation (0.771) indicates proximity to established factors. Introduce an overnight/intraday volatility term structure, such as (High-Low)/Close, to differentiate the mechanism from pure momentum/reversal.
- Amihud illiquidity is currently a 60-day median. Shorten the window to 20-30 days to capture faster transitions in microstructure friction, improving recency-weighted RankICIR.

## Concrete changes from the parent
1. **Integrated an overnight-intraday volatility term structure (Parkinson range proxy) and a 30-day Amihud illiquidity window.** — Shortening the illiquidity window allows the signal to react faster to microstructure regime changes, while the Parkinson proxy differentiates the factor from plain momentum, reducing style crowding.
2. **Replaced additive ZSCORE combination with cross-sectional RANK for each component before final smoothing.** — Ranking components before summing ensures uniform contribution across the cross-section and limits the influence of extreme outliers, leading to more robust factor distributions and lower turnover.

