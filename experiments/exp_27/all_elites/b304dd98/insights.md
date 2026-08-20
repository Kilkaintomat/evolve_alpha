# Factor `b304dd98` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3936fa58`; explore=`998bea36`; inspirations=`372753ca`, `1d125e63`

## Why this mutation
This mutation preserves the institutional flow/liquidity composite structure while addressing the identified weaknesses in turnover (reducing DECAYLINEAR window) and signal robustness (introducing rank-based transforms and volatility normalization). The inclusion of a microstructure spread-proxy and beta-residualized returns targets better idiosyncratic signal isolation as requested by the insights.

## Insights used
- Current signal turnover (11.7) exceeds the 10x target for low-churn factors. Reduce the DECAYLINEAR window from 60 to 40 to balance responsiveness with the turnover regularizer penalty.
- The factor relies on raw returns in the correlation calculation. Use beta-residualized returns for the flow proxy to isolate idiosyncratic institutional accumulation from market-wide movements.
- Introduce a robust rank-based transformation (RANK) for all inputs before combining to prevent outliers from dominating the cross-sectional ranking.

## Concrete changes from the parent
1. **Replaced raw return inputs with beta-residualized returns in the institutional flow proxy.** — Using residual returns isolates stock-specific institutional accumulation from systematic market movements, improving factor alpha consistency.
2. **Reduced temporal smoothing window (DECAYLINEAR) from 60 to 40 bars.** — Shortening the smoothing window increases signal responsiveness and helps lower the annual signal turnover toward the target threshold.
3. **Applied cross-sectional RANK to all sub-components before linear combination.** — Standardizing inputs via RANK prevents extreme outliers from volatility or liquidity spikes from dominating the composite signal.

