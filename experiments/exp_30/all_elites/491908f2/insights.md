# Factor `491908f2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`96233962`; explore=`24897946`; inspirations=`51d9f814`, `39b8ab94`

## Why this mutation
I am introducing a volume-weighted reversal signal that incorporates overnight-intraday decomposition to diversify away from price-quantile crowding. By conditioning the reversal on abnormal volume and dividend yield, the factor targets structural liquidity frictions rather than simple momentum, while the longer decay window ensures lower signal turnover.

## Insights used
- Current turnover (1030.8) is excessively high, destroying fitness (turnover_reg 2.577). The 20-bar window is too reactive. Increase smoothing or switch to a lower-frequency mechanism.
- Introduce an overnight-intraday decomposition. Compare (Open/Close) returns to standard close-to-close returns to capture gap-specific anomalies that are less crowded than price-quantile strategies.
- Incorporate dividend yield as a conditioning filter; names with high trailing dividend yield often exhibit different reversal characteristics. Use DIV_YIELD as a multiplier to dampen or amplify the reversal signal.

## Concrete changes from the parent
1. **Implemented a volume-conditioned overnight and intraday reversal composite with dividend yield scaling.** — Combining overnight gaps and intraday returns captures regime-specific reversal, while volume conditioning filters noise. Scaling by dividend yield adjusts for structural differences in high-yield stocks, which reduces style crowding and improves signal persistence.
2. **Switched from a 20-bar window to a 120-bar decay window for signal aggregation.** — The 20-bar window was too reactive, leading to excessive churn. A 120-bar decay window stabilizes the signal and dramatically lowers turnover, directly addressing the fitness-destroying turnover penalty.

