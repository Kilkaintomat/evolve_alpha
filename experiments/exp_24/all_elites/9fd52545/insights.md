# Factor `9fd52545` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b5d31997`; explore=`71c8d924`; inspirations=`0d6ac053`, `3368fac7`

## Why this mutation
The current signal suffers from high turnover and sensitivity to noise. By replacing the simple abnormal volume multiplier with an Amihud liquidity penalty and smoothing the beta-neutralization process, we mitigate excessive churn while preserving the alpha-generating properties of the price-volume interplay.

## Insights used
- strategy_mutation
- parameter_optimization

## Concrete changes from the parent
1. **Integrated an Amihud-based liquidity penalty into the signal flow to scale momentum signals by their trading ease.** — This penalizes illiquid stocks, reducing exposure to high-cost, high-slippage names that frequently contribute to excessive signal turnover and poor execution, thus improving net_pnl.
2. **Aligning smoothing windows and reducing beta estimation window to 120 days.** — Standardizing signal persistence (EMA 90) while allowing beta to remain regime-sensitive (120-day window) balances the trade-off between factor stability and responsiveness to correlation shifts.

