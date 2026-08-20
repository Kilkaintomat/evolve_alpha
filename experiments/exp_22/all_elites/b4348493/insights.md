# Factor `b4348493` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2637fe20`; explore=`e226bb7c`; inspirations=`900f0de6`, `c318abb5`

## Why this mutation
I integrated a dynamic regime-switching mechanism using the trend of USDRUB to gate the momentum signal, replacing the static Parkinson-based dampening which suffered from stability issues. I also reduced signal churn by implementing a longer 60-day EMA smoothing window, directly addressing the turnover regularizer penalty while preserving the predictive power of the multi-factor residual momentum.

## Insights used
- High style_max_corr (0.728) indicates reliance on standard momentum/reversal clones. Replace residual momentum components with macro-conditioned tilts like USDRUB-beta or Brent-trend interaction to achieve genuine alpha independence.
- Signal turnover (31.3) is too high, leading to significant regularizer penalty. The 20-day EMA smoothing is insufficient. Implement a slower decay or rank-based thresholding to lower turnover while preserving predictive power.

## Concrete changes from the parent
1. **Introduce a macro-conditioned regime gate; specifically, modulate the momentum signal by the 60-day trend of USDRUB to adapt to currency-sensitive market regimes.** — This moves the factor away from static momentum clones by injecting exogenous context, which is key to improving style_max_corr and long-term stability.
2. **Increase EMA smoothing window to 60 days; specifically extended the final smoothing from 20 to 60 days.** — This aggressively targets the high annual signal turnover (31.3) identified in historical metrics, aiming to lower the turnover regularizer and improve the net fitness.

