# Factor `c962b132` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`e7439d5d`; explore=`4022a3e0`; inspirations=`6303431d`, `3ca67649`

## Why this mutation
I am refining the high-performing price-VWAP deviation mechanism by increasing the decay-smoothing window to stabilize the signal against noisy microstructure fluctuations and reduce excessive turnover. I also implemented a volume-relative scaling feature to ensure the factor prioritizes liquid price-discovery regimes, further improving the RankIC and reducing the turnover regularizer penalty.

## Insights used
- [strategy_mutation][beneficial][medium]: The close/vwap signal is a microstructure proxy. Improve by combining with turnover-weighted volume imbalances (e.g., 'volume' / rolling mean 'volume') to isolate genuine liquidity pressure from noise.
- [strategy_mutation][harmful][high]: High signal turnover (206.5) degrades fitness. Autocorrelation (0.347) indicates rapid decay. Increase DECAYLINEAR windows or incorporate low-frequency filters like 252-day EMA to move toward 0.9 autocorrelation goal.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 60 to 120 bars.** — Extending the decay window stabilizes the factor ranking, which reduces the signal turnover penalty. This shift helps move the factor toward the desired high autocorrelation (≥ 0.9) and mitigates the noise in short-term microstructure signals.
2. **Introduced a relative volume weighting factor (volume / median 60-day volume).** — Scaling by relative volume ensures the factor is active and intense only when trading volume is elevated, effectively filtering out low-liquidity noise and focusing on genuine price-discovery pressure.

