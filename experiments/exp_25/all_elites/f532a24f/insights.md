# Factor `f532a24f` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`232e72b3`; explore=`41f17b6f`; inspirations=`3f7be14a`, `983cedba`

## Why this mutation
This model blends the momentum-sensitivity of the first parent with the volume-conditioned microstructure signals suggested by the second. By integrating a liquidity-weighted VWAP-deviation component with a faster, optimized decay, we aim to reduce the signal turnover and improve the RankIC while maintaining the structural integrity of the beta-neutral book.

## Insights used
- The signal turnover is too high (31 vs <10 target). The DECAYLINEAR(20) is not sufficient to dampen the ranking volatility.
- The beta-residualization is performed AFTER combining raw signals. Perform residualization on individual components before combination to isolate idiosyncratic alpha.
- The 250-day window for REGBETA is too slow for MOEX dynamics.

## Concrete changes from the parent
1. **Component-wise beta-residualization to isolate idiosyncratic alpha before cross-sectional combination.** — Residualizing each alpha component before merging them reduces the noise impact of market correlations, preventing common-factor dominance and improving the stability of the long-short book.
2. **Transition to a more responsive 60-day window for beta-residualization.** — MOEX dynamics change rapidly; historical data suggests a 60-day beta window adapts better to regime shifts than the standard 250-day window, preserving factor signal strength over time.
3. **Integrated liquidity-weighting using turnover ratio as a cross-sectional dampener.** — Liquidity-weighting ensures the model focuses on names with predictable execution, directly addressing the fitness penalty associated with high-turnover signals and improving execution quality in the long-only book.

