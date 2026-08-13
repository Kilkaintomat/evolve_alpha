# Factor `9dd86ecb` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`17228ac6`; explore=`63e90003`; inspirations=`03562906`, `67fa6b8b`

## Why this mutation
I am combining the structural robustness of the 60/120-day trend blend with a new, reactive microstructure-liquidity interaction to address high autocorrelation while improving recency-weighted metrics. By incorporating an Amihud-weighted reversion and tightening the rank smoothing, this mutation aims to lower churn and stabilize performance across different market regimes.

## Insights used
- [strategy_mutation][beneficial][medium]: The micro_reversion (close/vwap - 1) is a standard mean-reversion signal. Introduce an Amihud liquidity interaction term to weight this signal by how easily the price can be pushed away from VWAP.
- [threshold_tuning][fragile][medium]: Factor autocorrelation (0.919) is high, indicating slow turnover but potential stagnation. Reduce the EMA smoothing window of the final rank from 5 to 3 to increase signal freshness.
- [strategy_mutation][beneficial][medium]: The macro_gate (RANK of USD/RUB trend) effectively reduces signal exposure during FX volatility, but relies on a simple 60-day window. Integrate Brent or RUONIA trends to improve regime-switching robustness.

## Concrete changes from the parent
1. **Integrated an Amihud-liquidity interaction term into the mean-reversion component.** — Weighting the mean-reversion signal by Amihud liquidity (ret.abs()/turnover) ensures that reversion signals are stronger when liquidity is tight, improving the signal's information content and reducing false positives in highly liquid names.
2. **Expanded the macro-regime gate to include a blend of USDRUB and Brent crude returns.** — Diversifying the macro-gate with Brent returns captures a broader set of external shocks beyond local currency volatility, improving the strategy's adaptive capability across different global market regimes.
3. **Reduced the final EMA signal smoothing window from 5 to 3 bars.** — The previous smoothing window induced excessive persistence (autocorr ~0.9). A shorter window improves signal freshness, allowing the ranking to react more quickly to short-term regime changes while keeping turnover manageable.

