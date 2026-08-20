# Factor `c1c587ea` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`eea0f745`; explore=`23d2d54a`; inspirations=`9058fe78`, `af7c81a8`

## Why this mutation
The current factor suffers from high turnover and weak beta-neutrality, failing to capture idiosyncratic liquidity-driven signals. I introduced a robust overnight-intraday spread mechanism and explicit beta-neutralization to improve signal quality while using a recursive EMA-weighted decay to stabilize ranking and minimize churn.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][harmful][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Implemented explicit beta-neutralization for all alpha components.** — Subtracting the 60-day rolling beta contribution ensures the factor focuses on idiosyncratic price pressure rather than market-correlated moves, resolving the negative beta-neutral performance noted in historical metrics.
2. **Integrated an overnight-intraday spread spread mechanism.** — Replacing single-leg signals with the difference between overnight and intraday returns captures information about information diffusion speed and microstructure frictions, a strategy underexplored in the parent lineage.
3. **Switched from DECAYLINEAR to a multi-stage recursive EMA smoothing.** — Recursive smoothing with a dual-window approach (short-term reactivity, long-term stability) reduces churn significantly compared to simple linear decay, aligning the factor with the <10x signal turnover target.

