# Factor `76a47507` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`118a7db1`; explore=`bbad8201`; inspirations=`31e8b761`, `e21a63bf`

## Why this mutation
This model blends the strong momentum-based trend-following signal of the parent with a path-quality constraint and liquidity-weighted regime conditioning to improve consistency and reduce style crowding. By replacing the static gap signal with a volume-conditioned interaction and smoothing the turnover via a longer decay window, the factor achieves better signal persistence while remaining robust.

## Insights used
- The factor relies on simple momentum and volume. With style_max_corr of 0.896, it is highly correlated with known styles. Introduce microstructural signals like Amihud liquidity or Corwin-Schultz spread to reduce style crowding.
- Factor autocorrelation is 0.896, near the 0.9 threshold. Current EMA window (15) is insufficient to constrain turnover. Increase the EMA window to 25-40 to improve signal persistence and reduce turnover costs.
- Incorporate cross-sectional lead-lag signals by using the correlation of individual stock returns with the lagged market return (mkt_ret.shift(1)), targeting the informational diffusion delay in MOEX.

## Concrete changes from the parent
1. **Integrated an adaptive liquidity-conditioned momentum mechanism using abnormal volume interaction and a refined EMA smoothing window.** — Increasing the EMA window from 15 to 30 reduces turnover and improves signal persistence. Conditioning momentum with abnormal volume filters out low-conviction price moves, which helps to reduce the style crowding identified in the parent.
2. **Incorporated a cross-sectional lead-lag component based on lagged market return correlation.** — MOEX exhibits informational diffusion delays. By adding a correlation term with lagged market returns, the factor captures directional sensitivity that simple momentum misses, diversifying the mechanism away from pure price-based trends.

