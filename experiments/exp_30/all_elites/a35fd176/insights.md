# Factor `a35fd176` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`64c94fd4`; explore=`55bfd973`; inspirations=`88a25a35`, `ae5329f3`

## Why this mutation
I am replacing the noisy squared-residual mechanism with a beta-neutral alpha factor that combines overnight return gaps and volume-price inefficiency. By incorporating a longer decay filter and volume-price normalization, this strategy directly addresses the high turnover and liquidity-cost issues identified in the lineage.

## Insights used
- High turnover (1760.3) destroys fitness via the 0.0025 penalty.
- The factor ignores beta-residualization.
- Incorporate volume-price interplay by using the ratio of 'value' to 'volume' (VWAP) against 'close' to capture liquidity-based pressure.
- Incorporate (open - shift(close, 1)) / shift(close, 1) as a separate signal component to capture gap-fill dynamics.

## Concrete changes from the parent
1. **Introduced a composite alpha factor blending overnight gap returns and VWAP-based microstructure inefficiency.** — Combining these distinct sources of alpha (overnight reaction and intraday execution drift) helps capture inefficiencies that pure price-momentum strategies miss.
2. **Applied beta-neutralization to the raw intraday return component.** — Subtracting beta-weighted market returns isolates idiosyncratic stock performance, reducing market-level noise in the ranking.
3. **Added a long-window DECAYLINEAR filter to the final signal.** — Smoothing the signal significantly reduces churn, stabilizing the cross-sectional ranking and reducing the turnover penalty.

