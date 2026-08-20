# Factor `2e7c943f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`619733cd`; explore=`2f23d608`; inspirations=`d47af0b4`, `1628c358`

## Why this mutation
The parent factor's reliance on a long 252-day beta window and high autocorrelation (0.968) makes it unresponsive to recent market shifts. By introducing a 63-day beta estimation window for sharper neutralization and incorporating an overnight gap signal as a fast-information component, the factor will balance structural persistence with better reactivity.

## Insights used
- The factor relies on Amihud-based momentum (idiosyncratic_ret/value). High factor_autocorr_raw (0.968) and turnover suggest the signal is too slow.
- The beta estimation window (252) is long. While stable, it might lag regime shifts. Test shorter windows (63/126) for REGBETA to capture more dynamic beta-neutralization in the current market regime.
- Little evidence of overnight/intraday alpha. The raw price input could be decomposed into (open-close(t-1)) and (close-open) to measure gap persistence versus intraday reversal, reducing reliance on slow momentum.

## Concrete changes from the parent
1. **Reduced the beta estimation window from 252 to 63 days and incorporated an overnight gap signal (open/close).** — Shortening the beta window improves sensitivity to current idiosyncratic correlations, while the overnight gap signal captures fast-information diffusion that the original long-decay momentum factor missed.
2. **Replaced the fixed 'value' denominator with a daily turnover ratio (volume / shares outstanding).** — Volume/shares outstanding (turnover_ratio) is a more robust, cross-sectionally comparable measure of liquidity than raw ruble turnover, which scales with price and market cap.

