# Factor `5a13a5d8` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`46c4199f`; explore=`fb519bba`; inspirations=`b9e1567e`, `a2c789b9`

## Why this mutation
I am combining the liquidity-sensitive microstructure approach with a more robust cross-sectional normalization to address signal turnover and RankIC decay. By replacing the noisy volume-weighted reversal with a more stable interaction between idiosyncratic residual returns and Amihud-based liquidity scaling, I expect to improve both the information horizon and the stability of the long-only book.

## Insights used
- [strategy_mutation][harmful][high]: The signal_turnover_ann is 218.6, causing a massive 0.547 fitness penalty. The DECAYLINEAR(200) is insufficient to stabilize the ranking.
- [mechanism_design][fragile][high]: The current signal ignores liquidity-specific anomalies. Propose integrating the Amihud illiquidity measure or price-volume divergence.
- [policy_bias_optimization][rigid][medium]: The factor currently combines overnight and intraday returns additively. Evidence suggests these have different decay profiles.

## Concrete changes from the parent
1. **Integrated an Amihud-style illiquidity measure using 60-bar median ratio of absolute returns to ruble turnover; specifically, `(ret.abs() / (val + 1e-9)).rolling(60).median()`.** — Illiquidity measures provide structural persistence and penalize noise-driven reversals that often fail due to transaction costs, improving the RankIC over pure price-based reversal signals.
2. **Separated intraday and overnight reversal components with distinct decay scales, replacing the unified DECAYLINEAR(200) with weighted aggregation.** — Overnight gaps and intraday drifts exhibit different decay profiles; treating them independently allows the model to preserve short-term microstructure alpha while smoothing the overall signal to reduce turnover.

