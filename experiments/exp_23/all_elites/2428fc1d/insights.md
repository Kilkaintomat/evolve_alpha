# Factor `2428fc1d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c448e4fc`; explore=`4dd03209`; inspirations=`8cd9bb86`, `35729aec`

## Why this mutation
The factor improves upon the previous momentum-based mechanism by introducing a robust path-quality filter (R-squared of the time-trend) and refining liquidity management. By replacing the noisy additive gap signal with this path-quality metric and utilizing abnormal volume relative to history, we expect better signal persistence and lower turnover.

## Insights used
- High factor_autocorr_raw (0.935) and signal_turnover_ann (38.7) indicate excessive churn. Replace current 12-day DECAYLINEAR smoothing with a longer-window EMA or a lag-based penalty to reduce turnover regularizer penalty.
- The liquidity adjustment (momentum / vol_avg) is naive. High volume often indicates price exhaustion. Switch to a liquidity-beta or a signed volume-price correlation to better capture microstructure information.
- The current mechanism is highly correlated with style anchors (style_max_corr=0.521). Introduce a macro-conditional tilt by interacting the momentum signal with recent USDRUB or Brent trends to differentiate from plain momentum.

## Concrete changes from the parent
1. **Replaced naive momentum with a path-quality-weighted idiosyncratic momentum signal using RSQUARE_T.** — Adding RSQUARE_T captures the 'trend quality' of the momentum, filtering out reversals and noise that plain linear-mean momentum often captures incorrectly.
2. **Integrated signed microstructure interaction between abnormal volume and macro-trends.** — Interacting abnormal volume (v / 60d_ma) with macro-trend (USDRUB delta) conditions the momentum on liquidity regimes, reducing reliance on plain style-anchored momentum.
3. **Increased smoothing from 12-day DECAYLINEAR to 60-day EMA.** — Expanding the smoothing window effectively reduces signal churn and turnover regularizer penalties, aligning with the goal of reducing signal_turnover_ann toward the target.

