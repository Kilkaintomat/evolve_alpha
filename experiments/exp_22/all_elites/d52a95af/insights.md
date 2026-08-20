# Factor `d52a95af` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`41b434bf`; explore=`b41687a7`; inspirations=`0ce3c517`, `3bd98312`

## Why this mutation
This evolution addresses the high signal-turnover and poor risk-adjusted performance by replacing the heuristic weightings with a ZSCORE-based cross-sectional normalization. It also introduces a volume-price gap anomaly to improve differentiation from standard momentum while utilizing shorter microstructure windows to capture decaying alpha more effectively.

## Insights used
- [strategy_mutation][harmful][high]: The signal turnover (152.9) is too high
- [policy_bias][beneficial][high]: Evidence of crowding in style_max_corr (0.757) suggests the current blend mimics standard momentum/reversal factors.
- [threshold_tuning][fragile][medium]: CS spread uses a 252d EMA which is slow.

## Concrete changes from the parent
1. **Normalized signal components using ZSCORE before combination to eliminate hardcoded heuristic weightings.** — Standardizing components via ZSCORE ensures that each factor contributes equitably to the final signal, reducing the influence of arbitrary weightings that often lead to style crowding and suboptimal signal-to-noise ratios.
2. **Incorporated an overnight-to-intraday gap signal (open/close) as a new anomaly layer.** — Integrating the gap signal provides a non-momentum source of alpha, helping to differentiate our factor from canonical momentum/reversal styles and improving style_max_corr metrics.
3. **Reduced microstructure window for CS spread from 252d to 60d.** — Shorter windows allow the factor to adapt more quickly to changing liquidity conditions, capturing micro-alpha before it decays, which directly addresses the high turnover issues and improves signal responsiveness.

