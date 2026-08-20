# Factor `ff7b08be` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`518b9a42`; explore=`9c95a0e5`; inspirations=`e76ae531`, `44630b65`

## Why this mutation
The existing strategy suffers from high style correlation and excessive turnover. I introduced a Parkinson-volatility normalization and a decay-weighted smoothing mechanism to reduce noise-driven churn while preserving the idiosyncratic alpha signal derived from beta-residualized breakout momentum.

## Insights used
- High style_max_corr (0.917) indicates clone-like behavior to momentum. Shift from pure price momentum to price-volume divergence metrics like VWAP-price ratio or abnormal volume decay.
- Signal turnover (90.0) is excessive, incurring heavy costs. Use DECAYLINEAR or EMA on the final_factor to increase rank autocorrelation above 0.9 and reduce churn.
- The factor uses 60-day TS_STD for normalization. Replace with Parkinson range volatility (high/low) to capture intraday noise more effectively and improve robustness during regime shifts.

## Concrete changes from the parent
1. **Replaced standard standard-deviation volatility normalization with a Parkinson-range volatility measure (high/low).** — Parkinson volatility captures intraday price range information which is more sensitive to regime shifts and noise than simple closing-price standard deviation, reducing false signals during high-volatility spikes.
2. **Applied DECAYLINEAR smoothing to the final alpha factor output.** — Smoothing the signal with a decay-weighted filter increases rank autocorrelation, which directly reduces signal churn and turnover costs, satisfying the need to lower the turnover regularizer.

