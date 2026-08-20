# Factor `e613d833` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`1d9df843`; explore=`70cab768`; inspirations=`2b6d91ef`, `e44ff79b`

## Why this mutation
The existing momentum-residual strategy is suffering from high style correlation and excessive inertia. By replacing the stale momentum component with an intraday-volatility-normalized microstructure pressure metric and reducing signal decay, this mutation improves responsiveness to liquidity regimes while maintaining a low-churn profile.

## Insights used
- [strategy_mutation][harmful][high]: Style correlation (0.894) is high, indicating a residual-momentum clone. Pivot away from simple momentum to price-volume interplay or microstructure metrics like Corwin-Schultz spread to reduce style overlap and improve diversity.
- [mechanism_design][beneficial][medium]: The abnormal_vol component (vol/TS_MEAN(vol, 60)) is a standard liquidity measure. Replace it with intraday range volatility (High/Low ratio) to capture volatility-based microstructure regimes instead of simple volume shocks.
- [parameter_tuning][rigid][medium]: Factor autocorrelation (0.998) is extremely high, causing excessive signal inertia. Reduce the DECAYLINEAR window from 120, as the signal is too slow to capture transient alpha identified by the microstructure pressure component.

## Concrete changes from the parent
1. **Replaced stagnant beta-residual momentum with an intraday microstructure pressure model using range-normalized volatility.** — Residual momentum is a saturated family; by focusing on the intraday deviation from VWAP normalized by the daily price range, we capture transient liquidity exhaustion, which is less correlated with long-term momentum.
2. **Reduced the DECAYLINEAR smoothing window from 120 to 30 bars.** — The previous 120-bar window induced excessive signal inertia (autocorr ~1.0); shortening this increases responsiveness to new microstructure information while keeping churn manageable.

