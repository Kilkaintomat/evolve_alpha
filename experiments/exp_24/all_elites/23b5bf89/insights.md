# Factor `23b5bf89` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e1cb71b4`; explore=`5674f80f`; inspirations=`82651b54`, `c22ff058`

## Why this mutation
This mutation balances signal persistence with microstructure precision by integrating Amihud-based liquidity interactions into the Corwin-Schultz framework. By simplifying the regime-filter to a sign-based binary switch and increasing smoothing windows, we directly address the high-turnover penalty observed in the parent while retaining the alpha-generating microstructure mechanism.

## Insights used
- strategy_mutation
- liquidity_microstructure
- parameter_tuning

## Concrete changes from the parent
1. **Integrated an Amihud-liquidity interaction term into the liquidity factor signal; specifically scaled the spread proxy by a normalized turnover-to-volume ratio.** — Adding Amihud-style liquidity weighting refines the Corwin-Schultz spread proxy by penalizing illiquid assets that carry high execution risk, which helps differentiate true alpha from microstructure noise.
2. **Replaced the continuous Z-score regime mask with a binary trend-sign switch based on 20-day market momentum.** — Continuous dampeners can be rigid during transitions; a binary sign switch based on market trend is a more robust way to capture regime shifts without over-constraining capital.
3. **Increased the DECAYLINEAR smoothing windows from 252/504 to 504/756.** — This significantly reduces signal churn and autocorrelation, directly addressing the >40% annual turnover penalty and moving the signal horizon closer to the 252-day fitness weight.

