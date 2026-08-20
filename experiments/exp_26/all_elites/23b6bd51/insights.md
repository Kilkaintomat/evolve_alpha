# Factor `23b6bd51` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`93e50340`; explore=`53e2ed4b`; inspirations=`776b9f9d`, `19095e48`

## Why this mutation
The current mechanism is highly churn-prone (46.8 turnover). I am replacing raw ZSCOREs with rank-based transformations to stabilize cross-sectional rankings and extending the smoothing window to lower turnover while incorporating an overnight gap signal to diversify information sources.

## Insights used
- [turnover_optimization][beneficial][medium]
- [strategy_mutation][neutral][medium]
- [turnover_optimization][harmful][high]

## Concrete changes from the parent
1. **Replaced ZSCORE with RANK normalization to clip outliers and increase ranking stability.** — ZSCOREs can be heavily skewed by transient extreme returns causing rankings to jump; RANK normalization makes the factor distribution uniform, dampening the impact of outliers and reducing turnover.
2. **Incorporated an overnight gap signal (Open/Close_lag) into the core alpha.** — The existing intraday microstructure signal was insufficient. Adding an overnight gap component captures the information diffusion from the previous close, diversifying the signal sources.
3. **Extended the final EMA smoothing from 20 to 60 days.** — High turnover metrics suggest the signal is too reactive; a longer smoothing window forces the model to capture persistent structural trends rather than noise.

