# Factor `1b0c6f74` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`d35bbcb6`; explore=`71a55c47`; inspirations=`af7c81a8`, `b33ba2bc`

## Why this mutation
I am introducing a beta-neutral volume-price interplay factor that replaces the redundant volatility clone. By using internal residualization with market returns and a microstructure-inspired volume-weighted price ratio, the factor improves stock-specific skill while reducing style crowding.

## Insights used
- Current volatility factor (TS_STD(value, 20)) has a style_max_corr of 0.984. It is a redundant style clone. The mechanism must shift to non-canonical price-volume interactions to reduce library crowding.
- The beta-neutral book B2 underperforms (b2_net_pnl: -0.4678). The factor has strong index exposure. Apply internal residualization using REGBETA(val, mkt_ret, 252) to improve stock-specific skill.
- Consider microstructure anomalies using Amihud liquidity or Corwin-Schultz spreads (high/low ratios). These measures are distinct from simple time-series volatility and are currently underrepresented.

## Concrete changes from the parent
1. **Implemented residualization of the core signal using market return projection to isolate idiosyncratic performance; specifically applied REGBETA with a 252-bar window.** — This directly addresses the high index exposure of the previous factor, ensuring the signal captures stock-specific dynamics and improving beta-neutral book performance.
2. **Replaced simple time-series volatility with a normalized price-volume interaction metric using VWAP-to-Close ratio interacted with abnormal volume.** — This shift away from canonical style anchors (volatility) into microstructure-based signals reduces style correlation and aligns with the need for non-redundant mechanisms.

