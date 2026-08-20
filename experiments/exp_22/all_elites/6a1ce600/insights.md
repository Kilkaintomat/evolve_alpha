# Factor `6a1ce600` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3e3d0a24`; explore=`bad8bbe5`; inspirations=`afd52c02`, `22a1711b`

## Why this mutation
To address the high turnover and crowding, I implemented a rank-based ensemble technique for component weighting and introduced a dividend-yield anomaly to diversify away from pure momentum. These changes should stabilize the ranking, reduce the turnover-related penalty, and lower the style_max_corr with canonical momentum factors.

## Insights used
- The signal turnover (82.5) is high, incurring a 0.206 fitness penalty. The raw signal composite is too sensitive; replace the linear weighting with a rank-based ensemble to dampen noise and lower turnover.
- The style_max_corr (0.89) is high, signaling crowding with momentum factors. Incorporate dividend-yield or seasonal calendar anomalies to reduce correlation with the canonical momentum style and gain library weight.

## Concrete changes from the parent
1. **Replaced linear composite weighting with a rank-based ensemble mechanism.** — Linear combinations of disparate signals often propagate noise and create sensitivity spikes. Rank-normalizing components before weighting ensures that no single noisy signal dominates the cross-section, which stabilizes the output and reduces turnover.
2. **Incorporated a dividend-yield anomaly as a style-diversifying component.** — The current factor is highly correlated with momentum (style_max_corr 0.89). Adding dividend yield, a structural value-like factor, reduces this correlation and provides an independent edge, improving the library's overall weight distribution.

