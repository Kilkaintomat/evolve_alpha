# Factor `f2d5448b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`88afc093`; explore=`e01d99ff`; inspirations=`cf3b6caa`, `63cc1482`

## Why this mutation
I am replacing the noisy, high-turnover mean-based liquidity interaction with a volatility-weighted residual return signal. By incorporating a Parkison-range volatility filter, I address the 'lottery stock' bias and stabilize signal turnover, moving towards a more robust idiosyncratic momentum mechanism.

## Insights used
- The factor relies on raw residual returns. Incorporate Parkinson range volatility (high/low) to adjust for risk, potentially lowering the style_max_corr and providing a fresh source of alpha.
- The overnight gap signal is a simple return. Replace with an interaction term between the gap and the trailing 252-bar volatility to filter out high-volatility lottery stocks.
- Signal turnover is 553.0, far exceeding the efficient threshold of ~10x. The 60-bar TS_MEAN is failing to constrain churn. Introduce DECAYLINEAR or EMA to smooth ranking weights.

## Concrete changes from the parent
1. **Replaced simple mean-based residual return with a volatility-adjusted interaction term.** — Using Parkinson range volatility to weight the residual returns helps filter out high-volatility, lottery-prone stocks, and adding a decay-based smoothing (DECAYLINEAR) reduces signal churn, which is critical for reducing turnover regularizer costs.
2. **Incorporated overnight gap scaled by long-term volatility.** — Scaling the overnight gap by 252-bar volatility normalizes the signal across different regimes, ensuring that the gap signal is not overly dominated by high-beta/high-volatility junk.

