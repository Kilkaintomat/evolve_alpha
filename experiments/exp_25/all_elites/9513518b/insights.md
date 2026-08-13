# Factor `9513518b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5c9e672b`; explore=`6788978b`; inspirations=`4a4408bd`, `7d4f9eaa`

## Why this mutation
Increased signal persistence using a cumulative volume-weighted momentum component and applied a non-linear activation to the macro trend to decouple it from noise, addressing the near-zero RankIC while maintaining the low-churn characteristic.

## Insights used
- The signal decay horizon is too short (1.0 bars) despite the 60-bar smoothing, indicating the information leaks quickly. Increase the smoothing window or introduce persistence via cumulative volume-weighted momentum.
- The factor currently misses intraday microstructure details. Incorporate Amihud liquidity or Corwin-Schultz spreads to condition the VWAP pressure signal on the cost of execution.
- The RankIC is near zero (-0.0031). The model captures regime-specific volatility but lacks directional predictive power. Explore combining VWAP pressure with relative strength to introduce a trending component.

## Concrete changes from the parent
1. **Integrated a cumulative, volume-weighted momentum component to the VWAP pressure signal to improve directional predictive power.** — The previous signal lacked directional strength. By adding a momentum-based component, we shift from pure liquidity-reversion toward a more balanced momentum-reversion hybrid.
2. **Replaced the linear USDRUB macro trend with a SIGN(trend) activation to normalize regime sensitivity.** — A raw delta is sensitive to extreme currency fluctuations. A sign-based activation forces a consistent binary regime filter, reducing sensitivity to macro noise.
3. **Incorporated an Amihud-style liquidity proxy (volume / price change) as a denominator for the pressure signal.** — Normalizing by liquidity (Amihud) ensures the pressure signal is weighted by the cost of trading, filtering out signals in illiquid or inactive names.

