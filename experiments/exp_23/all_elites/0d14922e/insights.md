# Factor `0d14922e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`20481350`; explore=`a13419b6`; inspirations=`692152ee`, `cb9caf0a`

## Why this mutation
I synthesized the price-volume interplay mechanism from Alpha#15 with the style-diversification objective by substituting raw 'high' with a VWAP-based execution pressure measure and introducing a regime-aware drift component using USDRUB. This reduces turnover by employing a longer, decay-weighted smoothing factor while shifting the alpha signature away from simple momentum toward microstructure idiosyncratic flow.

## Insights used
- [turnover_optimization]
- [mechanism_expansion]
- [strategy_mutation]
- [style_diversification]
- [model_robustness]

## Concrete changes from the parent
1. **Replaced short-window raw high-volume correlation with a longer-window decay-smoothed price-volume pressure signal; specifically shifted from 3-day rank correlation to a 60-day DECAYLINEAR of VWAP/Close ratio.** — This change directly addresses the high turnover penalty (96.0) identified as a primary performance drain. Smoothing over 60 days stabilizes the signal, and using VWAP/Close instead of High/Volume targets execution pressure, which is a structural feature that often persists longer than short-term correlations.
2. **Introduced regime-conditioned alpha by scaling the signal with the trailing trend of an exogenous macro variable (USDRUB).** — This addresses the negative Martin_recency metric by conditioning the signal on the broader market regime. By multiplying the idiosyncratic alpha by the trend of USDRUB, the factor adaptively scales its intensity during periods of currency volatility, helping to normalize performance across different market regimes.

