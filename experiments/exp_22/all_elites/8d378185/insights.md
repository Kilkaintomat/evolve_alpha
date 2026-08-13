# Factor `8d378185` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`26662550`; explore=`9e59c094`; inspirations=`d6dca84c`, `2ab1da82`

## Why this mutation
This model blends the strong structure of the high-fitness Parent 1 with a smoothing mechanism and relative-volume normalization to reduce turnover and improve tail sensitivity. By replacing raw volume with relative volume and adding DECAYLINEAR smoothing, the factor gains microstructure persistence while drastically lowering churn.

## Insights used
- The current factor mimics a short-term price-volume correlation anomaly. High signal turnover (128.2) reduces fitness significantly. Mutation should introduce a smoothing mechanism or longer window to lower turnover while preserving the RankIC.
- Factor autocorrelation (0.774) is moderate but turnover is high. Using DECAYLINEAR on the final ranking output could stabilize the signal and reduce the regularizer penalty without sacrificing predictive power.
- Using relative-volume to isolate liquidity-driven price pressure.

## Concrete changes from the parent
1. **Normalized volume input to relative volume and implemented DECAYLINEAR smoothing on the output.** — Normalizing by a rolling mean reduces the influence of static high-volume stocks, and DECAYLINEAR dampens the noise in the signal, reducing turnover penalties and improving Sharpe.

