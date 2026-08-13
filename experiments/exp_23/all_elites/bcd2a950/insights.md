# Factor `bcd2a950` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`78faec58`; explore=`0e41ca4a`; inspirations=`f018ed6f`, `5f69cdb7`

## Why this mutation
I am introducing a volume-price divergence mechanism (V-P correlation) to replace the failing residual momentum component, and shifting to a more responsive 20-bar smoothing window to lower autocorrelation while keeping the regime gating logic. These changes address the high inertia and poor beta-neutral performance noted in the lineage while introducing a structured mechanism to capture liquidity-flow anomalies.

## Insights used
- Factor autocorrelation (0.997) is extremely high, indicating excessive inertia. While this keeps turnover low (10.9), it limits sensitivity to new alpha. Reduce smoothing windows below 45/60 to improve recency.
- The negative beta-neutral performance (b2_net_pnl -0.13) suggests the residual momentum component is failing. Replace residual momentum with a cross-sectional interaction of volume-price divergence (e.g., VWAP-price ratio).
- Introduce a microstructure-based signal using the Amihud illiquidity proxy (absolute return divided by value) to capture liquidity-risk premiums directly.

## Concrete changes from the parent
1. **Replaced residual momentum with a volume-price divergence signal (close-to-VWAP ratio) and Amihud illiquidity proxy.** — Residual momentum was failing in beta-neutral tests; by switching to localized microstructure signals like VWAP divergence and Amihud risk premiums, we better capture liquidity-driven reversals that are less sensitive to market beta.
2. **Reduced the final smoothing window from 45 days to 20 days.** — The factor was too stable (autocorr 0.997), causing it to ignore recent regime shifts; a shorter smoothing window allows for faster adaptation to market alpha while maintaining a reasonable turnover level.

