# Factor `3162f082` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fb42616f`; explore=`000d9790`; inspirations=`64f9e0b9`, `1f604913`

## Why this mutation
This model addresses high turnover by implementing a non-linear decay (DECAYLINEAR) and enhances idiosyncratic capture by replacing the global market volatility gate with a stock-specific idiosyncratic volatility measure. These changes directly target the turnover penalty identified in the metrics while improving the quality of the beta-neutral signal.

## Insights used
- turnover_control
- signal_scaling

## Concrete changes from the parent
1. **Replaced EMA(60) with DECAYLINEAR(span=120) for smoother signal persistence and reduced turnover.** — EMA often introduces excessive reactivity for signals requiring long-term persistence; DECAYLINEAR provides a more controlled decay that reduces signal churn while maintaining information decay properties.
2. **Replaced global market volatility gate with an idiosyncratic volatility measure: 1 / (TS_STD(ret - beta * mkt, 20) + 1e-9).** — Replacing a global gate with a security-specific volatility measure better aligns the risk dampening with the beta-neutral objective, rewarding stocks with low idiosyncratic volatility.

