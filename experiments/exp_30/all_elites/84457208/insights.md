# Factor `84457208` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`66b503d3`; explore=`3957a3e1`; inspirations=`9f51479c`, `083fe757`

## Why this mutation
I am introducing a cross-sectional lead-lag signal between market returns and idiosyncratic stock returns to capture structural alpha, while simultaneously increasing the DECAYLINEAR window to reduce turnover. This balances the exploration of new predictive mechanisms with the refinement of signal stability to address high turnover costs.

## Insights used
- Factor turnover is excessive (77.4 vs <10 target). The decay_linear window (60) is too short for a low-churn signal. Increase the decay window significantly to 120-250 to stabilize ranking.
- Information decay is too fast (40 bars). The current mechanism fails to capture structural alpha. Introduce a cross-sectional lead-lag term using market returns to enhance beta-residual RankIC.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 60 to 200 bars.** — This increases signal persistence and significantly lowers annual turnover, directly improving the fitness by reducing the turnover regularizer penalty.
2. **Integrated a cross-sectional lead-lag interaction by adding the rolling correlation between individual residual returns and market returns.** — This captures lead-lag structural alpha that the beta-residualization alone misses, helping to improve RankIC and predictive edge.

