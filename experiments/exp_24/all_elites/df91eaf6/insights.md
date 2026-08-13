# Factor `df91eaf6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0eb0b49f`; explore=`be7118c7`; inspirations=`cad0125d`, `04cdf2cd`

## Why this mutation
The signal turnover is currently dominated by high-frequency noise from the abnormal_turnover and raw trend signals. By replacing the erratic decay windows and improving the regime mask, I aim to stabilize the signal and reduce churn while maintaining the core structural anomaly.

## Insights used
- The signal turnover is high (44.4) relative to the target (<10). The current EWMA halflife(500) fails to suppress noise.
- Introduce intraday-overnight spread (open/close vs close/open) as a new mechanism. Current reliance on daily bars ignores the microstructure profit inherent in overnight gap drift.
- The abnormal_turnover component uses a 20-day mean. Change to an EXPONENTIAL moving average to prioritize recent liquidity shocks over stagnant historical averages.

## Concrete changes from the parent
1. **Replaced high-frequency abnormal_turnover estimation with an exponentially weighted version (EMA) to prioritize recent liquidity shocks.** — Moving from a simple mean to an EMA allows the liquidity signal to adapt faster to sudden market liquidity bursts while acting as a smoother for the input signal.
2. **Integrated an intraday-overnight spread signal (Open/Close vs Close/Open) to capture microstructure drift.** — Recent research and lineage suggest daily bars often miss the overnight component; explicitly modeling the gap between market close and subsequent open adds a distinct, non-momentum alpha source.
3. **Increased signal smoothing half-life and replaced arbitrary weighting with a more conservative, regime-conditioned framework.** — High turnover (lineage: 130.4) indicates the signal is too responsive; lengthening the decay and smoothing the regime mask prevents excessive daily position reshuffling.

