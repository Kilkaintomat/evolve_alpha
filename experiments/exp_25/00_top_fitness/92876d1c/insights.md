# Factor `92876d1c` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`c7b14a75`; explore=`161cc7d6`; inspirations=`435ad55b`, `cf0dea5d`

## Why this mutation
The previous implementation suffered from excessive turnover and lack of persistence. I replaced the noisy, short-term micro-components with a structure-focused Corwin-Schultz spread proxy and a multi-scale trend decomposition to improve alpha persistence and reduce signal churn.

## Insights used
- High signal turnover (131.6) and low rank autocorrelation (0.661) lead to an excessive turnover penalty (0.329). Mutation should introduce a DECAYLINEAR or SMOOTHING function on the raw_alpha to encourage persistence.
- IC decay horizon is 1.0, indicating the signal is purely reactive and lacks persistence. Replace short-term volatility components with longer-term structural decay methods.
- Amihud liquidity proxy is heavily impacted by volume noise. Consider using Corwin-Schultz spread estimation from high/low prices as a more stable liquidity measure.

## Concrete changes from the parent
1. **Replaced the volatile Amihud liquidity proxy with a Corwin-Schultz spread estimator.** — Corwin-Schultz uses high/low price ratios to estimate bid-ask spreads, which is structurally more robust to volume noise than price/volume-based liquidity ratios, leading to more stable signal generation.
2. **Implemented a multi-scale trend decomposition using DECAYLINEAR and EMA.** — By combining a short-term reaction (EMA) with a long-term persistent trend (DECAYLINEAR), we force the factor to favor structural signals over noise, addressing the low IC decay horizon and high turnover issues.

