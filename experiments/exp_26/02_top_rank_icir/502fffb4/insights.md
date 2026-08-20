# Factor `502fffb4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a1ae36e8`; explore=`17228ac6`; inspirations=`63e90003`, `aa5e0641`

## Why this mutation
The current strategy suffers from excessive churning and high style correlation. By replacing the noisy overnight gap with an intraday-only volume-weighted price pressure signal and lengthening the trend decay, I expect to drastically reduce signal turnover and improve Martin recency, while creating a unique alpha source that reduces style overlap.

## Insights used
- strategy_mutation[beneficial][high]: High signal turnover (128.7) and low autocorrelation (0.55) indicate excessive churning.
- style_diversification[beneficial][medium]: The factor has style_max_corr of 0.744, suggesting significant overlap with existing momentum/reversion archetypes.
- signal_refinement[beneficial][medium]: The gap_signal (open/close) is noisy and contributes to high turnover.

## Concrete changes from the parent
1. **Replaced the volatile overnight gap signal with an intraday price-volume pressure component.** — Overnight signals are notorious for being noisy and contributing to high factor churn. Intraday pressure (VWAP-normalized divergence) captures institutional flow persistence more reliably, which should stabilize the signal and improve turnover metrics.
2. **Increased the trend component decay from 180 to 240 days.** — By lengthening the lookback window, we shift the strategy focus toward more persistent, structural trend momentum, effectively lowering the signal's sensitivity to transient daily noise and aligning it closer to the desired 10x turnover regularizer range.

