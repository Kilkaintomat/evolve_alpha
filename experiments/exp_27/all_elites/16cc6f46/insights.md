# Factor `16cc6f46` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0871ee5e`; explore=`1be18579`; inspirations=`598c0f6a`, `a3f09a09`

## Why this mutation
I am addressing the harmful signal turnover and inertia by introducing a multi-scale, market-residualized mechanism. By switching from a simple 30-day smoothing to a more responsive mechanism that uses Parkinson volatility to filter noise and a shorter correlation window, I aim to improve signal agility while keeping turnover costs manageable.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.939) and signal_turnover_ann (56.9) indicate redundant smoothing. The DECAYLINEAR(30) is overly aggressive for turnover control; reduce the window to 10-15 bars to improve signal agility.
- [mechanism_design][beneficial][high]: The intraday_p logic (close-open) is highly correlated with momentum styles (style_max_corr=0.862). Replace with overnight gap behavior: open-to-previous-close or gap-to-intraday drift to capture microstructure anomalies.
- [parameter_tuning][fragile][medium]: The noise_filter (20-bar range vol) is too slow. Replace rolling(20) with a shorter window or use Parkinson volatility (high/low) to better capture intraday dispersion changes.

## Concrete changes from the parent
1. **Implemented Parkinson range-based volatility normalization to replace simple close-based range filters.** — Parkinson volatility is more sensitive to intraday high/low extremes than standard mean ranges; using this as a denominator for the signal ensures we down-weight assets with erratic intraday noise, preventing them from dominating the factor.
2. **Transitioned from session-based returns to an overnight gap-to-intraday drift decomposition.** — Overnight gaps capture different informational risks than intraday movements; by using (open/prev_close - 1) as a separate signal component, we isolate microstructure patterns that session-based (close/open) returns miss, lowering style correlation.
3. **Modified temporal smoothing from fixed DECAYLINEAR(30) to a more agile 12-bar window.** — Shortening the smoothing window aligns the alpha faster with current regimes, reducing the inertia that caused the high signal_turnover_ann, while the rank-based normalization keeps the cross-section stable.

