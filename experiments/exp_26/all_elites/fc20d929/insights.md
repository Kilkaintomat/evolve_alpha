# Factor `fc20d929` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5631406f`; explore=`af17aed1`; inspirations=`ab78e288`, `d32338cc`

## Why this mutation
I have stabilized the fast-turnover microstructure signal by replacing the rigid 20-day volatility scaling with a more robust quantile-based normalization. Furthermore, I decoupled the overnight and intraday components to optimize their individual contribution to alpha, and introduced a slower decay mechanism to align with structural trends rather than noise.

## Insights used
- The factor has high turnover (122.5) and low rank autocorrelation (0.753), dragging fitness. Transition from fast intraday/overnight signals to more persistent structural trends to improve signal stability.
- The use of (vol_damp + 1e-6) is a basic stabilizer. Replace with a more robust scaling using TS_RANK or quantile-based normalization to mitigate extreme outliers in volatility.
- Explore overnight gaps vs. intraday momentum separately. The current sum (gap + intraday) forces a symmetric treatment of both that may mask distinct alpha sources.

## Concrete changes from the parent
1. **Replaced simple volatility dampening with a robust quantile-based stabilizer via ZSCORE(TS_RANK(vol_damp, 60)).** — Minimizes the impact of volatility outliers on the signal magnitude and improves cross-sectional stability by using relative rather than absolute volatility rank.
2. **Decoupled overnight (log open/prev_close) and intraday (log close/open) trends into distinct components.** — Allows the model to weight these disparate information sources differently, preventing the masking effect caused by simple linear summation.
3. **Increased decay horizon for the composite trend signal from 10 to 60 days.** — Lengthening the memory of the trend signal reduces the rank churn (autocorrelation improvement) and lowers turnover costs, which is critical for long-term fitness.

