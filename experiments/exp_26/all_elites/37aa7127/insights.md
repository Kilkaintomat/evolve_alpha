# Factor `37aa7127` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`45637f83`; explore=`76e1a172`; inspirations=`bee5edcc`, `33439000`

## Why this mutation
The prior iteration suffered from excessive turnover (206.8) and signal lag. This mutation preserves the overnight gap logic but applies more robust smoothing (EMA120) and integrates a volatility-normalized microstructure filter to improve risk-adjusted returns and reduce churn.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Increased EMA window for the overnight gap signal from 90 to 120 and introduced a sharper vol-scaling mechanism.** — This change directly addresses the high turnover (206.8) and low ICIR issues by forcing the signal to be more persistent; longer decay windows are effective for reducing churn in microstructure-sensitive factors.
2. **Changed the regime filter from a subtractive RANK to a multiplicative binary-like scaling based on the USDRUB daily trend sign.** — This directional macro-gate allows the signal to maintain information density during stable regimes, correcting for the previous approach that reduced coverage and signal strength too aggressively.

