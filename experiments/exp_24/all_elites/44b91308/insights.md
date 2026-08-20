# Factor `44b91308` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`eea0f745`; explore=`890ecd5e`; inspirations=`7cf4b230`, `9525464b`

## Why this mutation
The factor currently suffers from high turnover and poor beta-neutral performance. By introducing residualization against market returns and incorporating a liquidity-based Amihud proxy instead of just Corwin-Schultz spread, we aim to isolate idiosyncratic price pressure and reduce churn.

## Insights used
- [policy_bias_optimization][harmful][high]
- [mechanism_expansion][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Implemented residualization of microstructure signals against market returns to isolate idiosyncratic alpha.** — The current factor's negative beta-neutral net_pnl indicates it is effectively picking up market directional correlations. Residualization ensures the ranking is based on stock-specific price pressure, which is critical for a neutral book.
2. **Replaced the Corwin-Schultz spread with an Amihud liquidity proxy (value divided by absolute returns).** — Amihud liquidity is a more robust indicator of market impact and order-flow friction, capturing microstructure signatures that are less style-correlated than return-based spreads.
3. **Increased signal smoothing to a 120-day window and used a tanh-based market regime filter.** — Higher smoothing reduces signal churn as requested, while the continuous tanh filter replaces binary switching to provide smoother, more stable regime-conditioned signals.

