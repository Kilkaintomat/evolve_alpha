# Factor `c175950c` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`cf3b6caa`; explore=`f0a0d89a`; inspirations=`88afc093`, `e01d99ff`

## Why this mutation
To move away from saturated momentum/reversal clones and reduce execution churn, I replaced the RSI-style price ratio with a liquidity-conditioned macro-tilt. By scaling a volatility-adjusted return signal with the USDRUB trend and volume-price interaction, the factor targets idiosyncratic alpha less correlated with existing style factors.

## Insights used
- [strategy_mutation][harmful][high]
- [new_mechanism][beneficial][high]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Replaced price-only RSI structure with a macro-conditioned return signal; specifically used beta-residual returns scaled by the USDRUB trend.** — The RSI-style mechanism was a style clone with excessive turnover. Macro-conditioning against USDRUB introduces an independent structural alpha source, reducing correlation with standard price momentum/reversal styles.
2. **Integrated volume-price interaction using VWAP-deviation normalization.** — Normalizing returns by the deviation from VWAP provides a measure of price discovery quality, which is less noisy than raw price changes and improves execution stability.

