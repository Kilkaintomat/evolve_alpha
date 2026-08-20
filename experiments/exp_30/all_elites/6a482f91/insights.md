# Factor `6a482f91` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`c0574e5b`; explore=`2e3ab6af`; inspirations=`82579af3`, `cee72b8c`

## Why this mutation
I integrated a beta-neutralization mechanism using 250-bar rolling OLS to remove market noise, and applied a long-term (100-bar) EMA to significantly reduce signal churn and turnover costs. This approach addresses the high-turnover failure identified in both parents while preserving the structural momentum signal.

## Insights used
- The signal lacks beta-neutralization.
- Current turnover (330.8) and regularizer (0.827) are excessive, driving fitness negative despite positive RankIC.
- Shift toward 50-100 bar windows to capture more stable, persistent regime information.

## Concrete changes from the parent
1. **Implemented beta-neutralization by subtracting the product of rolling beta and market returns from the stock returns.** — Beta-neutralizing ensures the signal focuses on idiosyncratic price movement, which helps improve RankIC against the beta-residual target, as suggested by the parent's failure to capture stock-specific skill.
2. **Increased the lookback window to 100 bars and applied exponential smoothing (EMA) to the signal.** — This reduces the signal turnover and improves the decay horizon, directly addressing the excessive turnover costs seen in the high-churn parent programs.

