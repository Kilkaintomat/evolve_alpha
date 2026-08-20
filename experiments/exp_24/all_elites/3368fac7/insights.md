# Factor `3368fac7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7def41d8`; explore=`a19a5c47`; inspirations=`f0519a21`, `2bcc0764`

## Why this mutation
I am introducing a multi-horizon beta-residual blend to capture dynamic market-linkages and moving to a longer-term EMA smoothing window to drastically reduce the high turnover costs (35.2x) identified in the lineage. By combining these structural changes, the factor will become more robust and persistent, addressing the high-churn observed in previous experiments.

## Insights used
- The factor has high autocorrelation (0.944), leading to excessive turnover costs (60.3). Reduce EMA smoothing window (currently 10) to increase responsiveness and decrease rank stickiness.
- The residual alpha (beta-neutral return) uses a static 20-day regression. Introduce a multi-horizon regression blend (blend 10, 20, 60-day betas) to capture dynamic market-linkages better.
- Signal turnover is 35.2x, causing high regularizer costs (0.088). The 30-bar EMA is insufficient for smoothing. Increase EMA window to 60 or 90 to improve rank autocorrelation.

## Concrete changes from the parent
1. **Replaced static 20-day beta-neutralization with a weighted multi-horizon blend (10, 20, 60 days).** — Market beta regimes are often dynamic; blending horizons reduces the reliance on a single specific window, improving the stability of residual returns across different market phases.
2. **Increased EMA smoothing window from 30 to 90 bars.** — Higher smoothing reduces the high-frequency turnover that has been inflating the regularizer cost, forcing the signal to prioritize persistent alpha over daily noise.

