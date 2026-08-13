# Factor `f018ed6f` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`3b8036a4`; explore=`eab36a15`; inspirations=`3ac57855`, `5d30dc9d`

## Why this mutation
The current mechanism is highly stable but suffers from high turnover relative to its signal decay; I am replacing the simple EMA window with a decay-weighted momentum component to better align with the 40-bar decay horizon and using rank-based regime modulators to stabilize turnover.

## Insights used
- [turnover_optimization][beneficial][high]
- [parameter_tuning][rigid][medium]
- [mechanism_design][fragile][medium]

## Concrete changes from the parent
1. **Replaced fixed EMA smoothing with a decay-based weighting for momentum factors to better align signal persistence with the observed 40-bar decay horizon.** — Aligning the momentum lookback and smoothing with the information decay horizon reduces signal noise and improves RankICIR by preventing the factor from reacting to stale information.
2. **Switched from ZSCORE-based regime gates to logistic-transformed rank-based thresholds.** — Logistic sigmoids provide smoother, more robust capping of volatility and liquidity shocks than ZSCORE, preventing outliers from dominating the cross-sectional ranking.

