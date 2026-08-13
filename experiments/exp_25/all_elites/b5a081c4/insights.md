# Factor `b5a081c4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`13fd886f`; explore=`1c84d2e1`; inspirations=`b0bd85d0`, `9065ef9d`

## Why this mutation
I have shifted the signal from momentum-based to a microstructure-informed model using intraday gap behavior and volume-conditioned reversal, addressing the stylistic crowding of the previous RSI-momentum approach. By replacing the static 252-bar beta with a 60-bar adaptive residualization and incorporating non-linear volume weighting, the factor becomes more responsive to regime-specific volatility and liquidity frictions.

## Insights used
- Current mechanism is a style clone (style_max_corr 0.979). The RSI-based momentum is saturated; agent must pivot to non-momentum mechanisms like liquidity, volume-price interaction, or macro-regime conditioning to improve library diversity.
- Residual return calculation uses 252-bar REGBETA. This is too static for regime-shifting markets. Use a faster adaptive beta (e.g., 60-bar) to improve the alpha-neutrality of the signal.
- The abnormal volume weight (rel_vol) is currently linear. Apply a non-linear transformation like RANK(rel_vol) or LOG(rel_vol) to dampen outliers and reduce ranking volatility.

## Concrete changes from the parent
1. **Replaced standard return-based momentum with a microstructure-informed intraday signal (overnight gap relative to daily price range) residualized against an adaptive 60-bar beta.** — Standard momentum is saturated and style-crowded; shifting to overnight gap dynamics captures structural microstructure information that is less correlated with long-term price trends. The adaptive 60-bar beta improves beta-neutral tracking in shifting regimes.
2. **Applied LOG and ZSCORE transformation to volume-based weights to dampen extreme outliers.** — Linear volume metrics are often dominated by spikes; non-linear scaling improves signal robustness and reduces turnover by preventing single-day events from forcing excessive position rebalancing.

