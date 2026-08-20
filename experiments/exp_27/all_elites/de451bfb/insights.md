# Factor `de451bfb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`53f65a9c`; explore=`3fd93053`; inspirations=`d5fe04cf`, `60ec458c`

## Why this mutation
The previous implementation suffered from extreme persistence (autocorr 0.999) and inverted signal directionality. By combining a faster decay for the microstructure signal with a sign-flip and a liquidity-aware non-linear filter, this version aims to improve signal responsiveness and better isolate alpha from pure volatility noise.

## Insights used
- [strategy_mutation] (harmful) (high): The signal has near-zero RankIC (-0.0196) and negative t-stat (-4.99), indicating the current microstructure-regime interaction is inverted. Flip the signal sign (return -ZSCORE) to capture the intended reversal/alpha direction.
- [mechanism_change] (rigid) (high): The 120-day DECAYLINEAR smoothing is too aggressive, resulting in an ic_decay_horizon_raw of 1.0. This destroys predictive information. Reduce the smoothing window to 5-10 bars to preserve intraday/short-term alpha signals.
- [mechanism_change] (fragile) (medium): The Corwin-Schultz spread proxy (high/low)^2 is highly correlated with volatility, leading to a style_max_corr of 0.8. Introduce an volume-based filter (e.g., turnover/value interaction) to differentiate from pure volatility and reduce style crowding.

## Concrete changes from the parent
1. **Inverted signal directionality and significantly reduced smoothing window duration; specifically changed -ZSCORE to ZSCORE and DECAYLINEAR(120) to DECAYLINEAR(12).** — The original signal had negative IC and t-stats, implying it was counter-trend when it should have been trend-following or vice-versa. Reducing the decay window from 120 to 12 bars prevents the signal from becoming stale, which was causing the reported ic_decay_horizon_raw of 1.0.
2. **Introduced a volume-turnover interaction filter to de-correlate the microstructure signal from pure volatility; added multiplication by normalized trading volume (volume/TS_MEAN(volume, 60)).** — The Corwin-Schultz proxy was style-crowded (0.8 correlation with volatility). Filtering by normalized volume ensures that high-volatility, low-liquidity spikes (microstructure noise) are dampened, while high-liquidity volatility is preserved.

