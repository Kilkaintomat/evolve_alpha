# Factor `1ad37a7e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d7eaa9a6`; explore=`70e7d9ce`; inspirations=`81ec65e2`, `1e977b4a`

## Why this mutation
The current factor relies on simple mean reversion and slow, quarterly-aligned VWAP pressure. We introduce an overnight return gap component and lead-lag cross-sectional residualization to capture short-term information and improve the RankIC, balancing turnover regularization with increased signal sensitivity.

## Insights used
- [mechanism_expansion]
- [parameter_tuning]
- [strategy_mutation]

## Concrete changes from the parent
1. **Incorporated overnight information by adding the Return Gap (Open/Close ratio) to the VWAP divergence signal.** — Overnight price moves often contain unique information missed by intraday VWAP metrics; this addition helps capture short-term volatility anomalies before the liquid market opens, improving overall predictive performance.
2. **Applied a cross-sectional lead-lag adjustment by subtracting the current beta-residual return of the market from the signal.** — By neutralizing the systemic market lead-lag residual, we enhance the factor's cross-sectional RankIC and reduce the risk of unintentionally holding beta-exposed positions, matching the requirement for beta-neutral performance.
3. **Adjusted the signal smoothing window from 63 to 42 bars and applied a signed power transformation to relative turnover.** — Reducing the window increases sensitivity to recent regime shifts, while the signed power transform prevents liquidity-driven spikes in volume from creating excessive turnover, balancing signal persistence with churn.

