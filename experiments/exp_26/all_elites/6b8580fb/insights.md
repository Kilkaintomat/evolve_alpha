# Factor `6b8580fb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0a562f67`; explore=`9ebba314`; inspirations=`39c17fc3`, `7fa2f275`

## Why this mutation
I am extending the recency-based mechanism by introducing adaptive volatility-based volume normalization and a multi-horizon path-quality constraint. This addresses high turnover and drawdown sensitivity while preserving the successful IMAX-based structural alpha.

## Insights used
- turnover_reduction
- mechanism_diversification
- parameter_optimization

## Concrete changes from the parent
1. **Replaced simple relative volume with volatility-adjusted volume normalization.** — Using VOL_ADJ = v / (EMA(v, 60) + 1e-9) normalized by rolling price range stabilizes volume shocks and ensures the factor ranks stocks by conviction rather than raw spikes, reducing turnover.
2. **Expanded recency (IMAX) window from 30 to 60 days.** — Lengthening the lookback window creates a slower, more persistent signal that reduces unnecessary churn, directly targeting the high signal_turnover_ann noted in the lineage.
3. **Integrated signed currency macro-regime interaction.** — Multiplying the recency signal by SIGN(DELTA(USDRUB, 60)) creates a Regime-Switching Alpha that aligns the factor with systemic FX trends, reducing style correlation with pure momentum strategies.

