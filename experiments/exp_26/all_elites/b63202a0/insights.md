# Factor `b63202a0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ccf2a15a`; explore=`400ce7f1`; inspirations=`a9bdc3aa`, `ca78de1a`

## Why this mutation
The signal suffers from high turnover and noise due to aggressive short-term reversals. By introducing volatility-normalized price pressure and institutional flow conviction, we stabilize the ranking, and increasing the EMA horizon filters out high-frequency noise that currently inflates turnover costs.

## Insights used
- The signal is too slow (factor_autocorr_raw=0.987, signal_turnover_ann=27.1). The DECAYLINEAR(60) window on the alpha creates excessive persistence, hurting fitness via turnover regularization. Reduce smoothing window length to 10-20.
- High turnover (204.0) and low autocorrelation (0.495) suggest the signal is noisy and churns frequently. Increase EMA spans in gap_signal to suppress high-frequency noise and improve IC stability.
- The current signal uses static EMA weighting. Introduce a time-series volatility normalization (ZSCORE of price_pressure) before ranking to ensure the mean-reversion component reacts dynamically to market volatility.

## Concrete changes from the parent
1. **Replaced static EMA windowing with a more responsive 20-day DECAYLINEAR smoothing for the gap and pressure components.** — Decay-based smoothing rewards recent information more effectively than simple EMA, reducing the signal's information decay horizon while stabilizing turnover.
2. **Normalized the price pressure signal using 60-day rolling volatility before ranking.** — Volatility-normalizing the mean-reversion signal prevents high-volatility regimes from dominating the cross-section, which improves the stability of the beta-neutral book's alpha.

