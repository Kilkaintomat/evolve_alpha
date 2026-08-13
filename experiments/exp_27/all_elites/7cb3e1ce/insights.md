# Factor `7cb3e1ce` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`01b29d01`; explore=`b4131e29`; inspirations=`bfab8f49`, `edc31411`

## Why this mutation
Used Parent 2's microstructure-heavy mechanism but replaced the noisy 60-day window components with a more robust, faster-moving 20-day decay. Introduced a volume-price correlation component to capture institutional conviction, ensuring the signal is backed by liquidity and reducing the turnover penalty.

## Insights used
- [strategy_mutation][beneficial][high]
- [parameter_optimization][beneficial][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Shortened the signal decay and volatility windows from 60 days to 20 days.** — High autocorrelation and turnover in previous versions suggested the 60-day horizon was too slow and noise-ridden; shortening the horizon increases responsiveness to microstructure exhaustion.
2. **Integrated an institutional flow proxy using return-volume correlation.** — Volume-price interplay is a more robust indicator of institutional conviction than raw price drift, helping stabilize rank IC and mitigate the turnover penalty.
3. **Replaced additive ZSCORE components with a multiplicative structure.** — Multiplicative interactions between gap-based and liquidity-based indicators reduce the influence of extreme distribution tails, leading to a more consistent cross-sectional ranking.

