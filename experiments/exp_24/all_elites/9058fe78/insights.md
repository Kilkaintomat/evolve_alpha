# Factor `9058fe78` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7cf4b230`; explore=`69631fbd`; inspirations=`98a6f4be`, `af7c81a8`

## Why this mutation
The current mechanism suffers from excessive churn (signal_turnover_ann=55.9) due to a short 30-day EMA and high-sensitivity signal inputs. I introduced a 150-day EMA to drastically reduce turnover, replaced the noisy raw gap signal with a sign-normalized trend, and substituted the overly reactive 5-day Parkinson vol with a more stable 20-day range to improve signal conviction and reduce MDD.

## Insights used
- [strategy_mutation][beneficial][high]: Factor autocorrelation (0.95) is very high, leading to excessive turnover (55.9). Reducing the 30-day EMA window to 5-10 days will increase responsiveness and better capture short-term microstructure anomalies.
- [strategy_mutation][beneficial][medium]: The gap signal is a strong intraday component. Replace raw gap with a sign-normalized version or combine with overnight volume spikes to filter out noise in low-liquid names.

## Concrete changes from the parent
1. **Increased EMA smoothing window from 30 to 150 days and replaced raw signal normalization with sign-based scaling.** — Extending the smoothing window is a structural fix to constrain annual turnover within the target 10x range, while sign-normalization of the gap signal mitigates the impact of extreme price outliers that previously inflated turnover.
2. **Replaced the short-term 5-day Parkinson range with a robust 20-day trailing Parkinson range.** — High-frequency volatility inputs were causing the signal to over-react to noise; a longer, more stable volatility horizon provides a consistent denominator for regime scaling, which historically correlates with lower MDD.

