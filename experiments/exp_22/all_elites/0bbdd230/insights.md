# Factor `0bbdd230` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`513bb5ac`; explore=`5a6a1033`; inspirations=`9b364f3d`, `e782f9d8`

## Why this mutation
I have replaced the high-turnover 21-day reversal with a more persistent 60-day decay-based signal to reduce turnover and improve signal stability. Additionally, I introduced a cross-sectional lead-lag term based on lagged market returns to better capture information diffusion anomalies, addressing the lack of performance persistence identified in previous iterations.

## Insights used
- [strategy_mutation][harmful][high]: High signal turnover (103.7) significantly drags down fitness. Replace 21-day reversal with a slower, decay-based signal or increase the EMA horizon to stabilize rank autocorrelation.
- [strategy_mutation][beneficial][high]: Introduce a cross-sectional lead-lag term (e.g., correlation of stock returns with lagged market returns) to capture information diffusion anomalies, moving away from pure momentum clones.

## Concrete changes from the parent
1. **Replaced the high-churn 21-day reversal with a 60-day decay-linear signal.** — Short-term reversals are prone to noise and high turnover costs. Using a 60-day decay-linear window enforces persistence and reduces signal turnover, which directly improves fitness by minimizing the turnover regularizer.
2. **Added a cross-sectional lead-lag factor by correlating individual returns with lagged market returns.** — Information diffusion is often slow; correlating current stock returns with past market returns helps capture lead-lag effects that pure momentum signals miss, diversifying the mechanism and reducing reliance on style-crowded strategies.

