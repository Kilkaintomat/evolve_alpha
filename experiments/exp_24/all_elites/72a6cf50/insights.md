# Factor `72a6cf50` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8f4fdf29`; explore=`8ccbf2cc`; inspirations=`6ec6ba8e`, `8a90f8b8`

## Why this mutation
I addressed the high turnover (161.3) by replacing the 60-day DECAYLINEAR with a more persistent 120-day decay, while simultaneously introducing an overnight gap component to capture microstructure anomalies that were previously missed. These changes prioritize signal persistence and leverage behavioral information leakages to improve the Sharpe ratio and decrease the turnover penalty.

## Insights used
- turnover_optimization: The factor has high turnover (161.3) leading to a significant penalty (0.403). Strategy: Increase smoothing window (60 -> 120 or 252) in DECAYLINEAR to lower rank autocorrelation.
- mechanism_mutation: Incorporate 'intraday vs overnight' split using (open/close) ratios as a new mechanism to capture overnight information leakages.
- beta_neutralization: Using 60-day REGBETA for neutralization matches the momentum window. Strategy: Decouple exposure by using a longer-term beta (252-day) for a more stable residual alpha calculation.

## Concrete changes from the parent
1. **Increased signal smoothing horizon using DECAYLINEAR from 60 to 120 bars.** — High turnover (161.3) is penalizing fitness significantly; a longer decay window enforces temporal persistence and reduces rank churn, which is a key contributor to the regularizer cost.
2. **Added an overnight gap component (open / prev_close) to the signal construction.** — Integrating overnight price action captures distinct behavioral patterns (information leakage) that are orthogonal to daily trends, diversifying the mechanism away from saturated momentum strategies.
3. **Switched from a 60-day to a 252-day lookback for beta neutralization.** — Using a longer-term beta estimate creates a more stable market-risk filter, preventing the residualization process from over-reacting to short-term market noise.

