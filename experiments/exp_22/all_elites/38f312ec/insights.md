# Factor `38f312ec` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`646e488d`; explore=`378dc8dc`; inspirations=`0d8f5832`, `5883c1be`

## Why this mutation
I have combined the high-performance momentum-conviction logic from Parent 1 with the macro-sensitivity and liquidity dampening mechanisms suggested by the insights. By introducing a USDRUB-trend macro factor, smoothing the volatility denominator, and incorporating a beta-residual return calculation, we expect to improve both the signal-to-noise ratio and the style-diversification profile (reducing style_max_corr).

## Insights used
- The factor has a high autocorrelation (0.95) and high annual signal turnover (45.8). The current mechanism is too slow to adapt but too noisy in rank, causing unnecessary regularizer penalties.
- Introduce a macro-tilt interaction. Multiply the current signal by the 20-day trend of USDRUB or Brent to capture regime-specific cross-sectional performance.
- The logic relies on raw price series. Use beta-residual returns (ret - beta * mkt_ret) as the primary input for the SLOPE_T calculation to align with the metric's objective.

## Concrete changes from the parent
1. **Integrated a macro-regime tilt by multiplying the core momentum signal by the 20-day trend of the USDRUB exchange rate.** — This change helps capture regime-specific performance, reducing reliance on pure equity-market momentum and thus lowering style_max_corr.
2. **Replaced raw 'adj_close' with beta-residual returns for momentum calculation using a 250-bar rolling beta estimate.** — Aligning the input to the target (beta-residual return) improves the RankIC by isolating idiosyncratic stock performance, a core requirement.
3. **Replaced the additive constant in the volatility denominator with a soft-thresholded non-linear transform (square root).** — Smoothing the denominator reduces extreme sensitivity to low-volatility outliers, which improves signal stability and reduces rank turnover.

