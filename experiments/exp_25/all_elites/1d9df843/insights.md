# Factor `1d9df843` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8244097e`; explore=`daf640e9`; inspirations=`72be62d8`, `584d3ae3`

## Why this mutation
The signal was improved by increasing the momentum lookback and applying a macro-regime gate focused on long-term trends to reduce noise and improve persistence. This addresses the harmful turnover penalty by slowing down the signal frequency while maintaining cross-sectional alpha.

## Insights used
- [strategy_mutation][rigid][high]: The momentum component uses a 12-bar window which is too short for sustainable alpha. Shift toward longer lookback windows (e.g., 60-120 bars) to align with the library's requirement for persistent mechanisms.
- [strategy_mutation][beneficial][high]: The current composite (0.6 momentum + 0.4 pressure) lacks regime sensitivity. Introduce an interaction term with macro context like 'brent' or 'usdrub' to condition the momentum bias on exogenous trends.
- [strategy_mutation][harmful][high]: The signal turnover is excessive (249.5), causing a high turnover penalty (0.624). Increase the decay of the momentum and pressure components to favor longer-lived signals and improve the Martin ratio.

## Concrete changes from the parent
1. **Increased the momentum lookback window from 12 bars to 120 bars to capture longer-term trends and reduce signal churn.** — Short momentum windows (12 bars) are prone to high-frequency noise and rapid turnover. Extending the window ensures the factor captures persistent structural alpha, better aligning with the long-only book requirements.
2. **Integrated a macro-regime gate by multiplying the alpha composite with the 120-day trend of the Brent oil price.** — Conditioning momentum on major exogenous macro trends (Brent) reduces sensitivity to idiosyncratic noise and improves signal robustness across different market environments.
3. **Applied more aggressive temporal smoothing using a 60-bar EMA to improve signal persistence and reduce the turnover penalty.** — The high signal turnover reported in the metrics was penalized severely. Applying a longer EMA reduces the frequency of rank changes, yielding a smoother and more cost-efficient signal book.

