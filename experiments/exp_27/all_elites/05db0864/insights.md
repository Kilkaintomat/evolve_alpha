# Factor `05db0864` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e90ddb9b`; explore=`1749b4cc`; inspirations=`def4d358`, `60ec458c`

## Why this mutation
I am replacing the high-turnover mean-reversion signal with an asymmetric overnight-intraday information diffusion mechanism. By weighting the overnight gap by relative turnover, the factor focuses on structural liquidity shocks rather than daily noise, addressing the harmful high-turnover and low-horizon insights.

## Insights used
- The signal has an ic_decay_horizon_raw of 1.0, indicating it is essentially noise or pure overnight reversal.
- Current turnover (67.6) is too high for a reversal-based signal.
- Shift focus to overnight/intraday return spread (Open-Close vs Close-Open) which better captures information diffusion patterns than current high/low range metrics.

## Concrete changes from the parent
1. **Implemented an asymmetric overnight/intraday information diffusion signal filtered by relative turnover.** — By comparing the overnight gap (close-to-open) against the intraday return (open-to-close) and scaling by a rolling volume-weighted liquidity proxy, the model targets persistent information diffusion patterns rather than high-frequency noise.
2. **Introduced a 60-bar DECAYLINEAR smoothing window to the signal.** — Expanding the smoothing window from a 21-bar EMA to a 60-bar DECAYLINEAR reduces signal volatility and churn, helping to meet the turnover target while allowing the alpha to persist longer than a single bar.

