# Factor `a7a14fcd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ed9ef467`; explore=`9dad45b2`; inspirations=`495e4c36`, `5e6ff89c`

## Why this mutation
The existing momentum-dominant strategy suffers from high style correlation and inconsistent recent returns. By introducing a gap-based intraday decomposition and replacing the rigid macro gate with a smooth tanh approach, we improve the signal's ability to adapt to regime changes while diversifying away from the style-saturated momentum cluster.

## Insights used
- style_diversification
- turnover_optimization
- performance_quality
- alpha_refinement

## Concrete changes from the parent
1. **Replaced binary macro-gating with a continuous tanh-based regime modulator.** — Binary gates create discontinuities and limit asset coverage. A tanh-based approach allows for smooth, non-linear scaling of signal strength based on FX volatility, improving adaptability to regime-shifts without hard-cutting liquidity.
2. **Integrated an intraday/overnight decomposition component.** — Decomposing returns into overnight gaps and intraday drifts captures distinct investor behaviors and microstructure frictions which were previously ignored in the momentum-heavy model.
3. **Increased signal smoothing to a 40-day EWMA.** — Signal turnover was significantly above the 10x target. Extending the smoothing window to 40 days directly addresses the turnover bottleneck and aligns the mechanism with medium-term anomaly horizons.

