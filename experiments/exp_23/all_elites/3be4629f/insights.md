# Factor `3be4629f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f2d19a4d`; explore=`107474c9`; inspirations=`d01b05a3`, `ef9dbd23`

## Why this mutation
This model integrates a volume-conditioned microstructure friction mechanism and a volatility-term-structure filter to stabilize signal regime dependency. By combining these structural features with a decay-linear smoothing approach, we balance rank persistence with responsive alpha identification.

## Insights used
- [strategy_mutation][beneficial][high]: Integrate intraday gap behavior: calculate (open/shift(close, 1) - 1). Overnight gaps often contain distinct information from the residual momentum used here.
- [strategy_mutation][beneficial][medium]: Parkinson volatility term structure filter is effective but currently applied as a scaling factor. Consider incorporating it as a cross-sectional rank-normalizer to handle vol-regime shifts more robustly.
- [strategy_mutation][beneficial][medium]: Explore 'volume-conditioned reversal' by replacing the basic VWAP divergence with a volume-weighted spread (e.g., (close-vwap)/vwap * (volume/daily_adv)).

## Concrete changes from the parent
1. **Integration of volume-weighted microstructure friction and overnight gap behavior.** — Incorporating overnight gaps and volume-weighted pricing deviations targets microstructure frictions that are distinct from standard momentum-based trends, improving signal diversity and reducing correlation to existing library factors.
2. **Cross-sectional rank-normalization using a Parkinson-based volatility term structure.** — Shifting from a multiplicative scaling to a rank-norm approach for volatility regime adjustments ensures signals remain well-distributed across the cross-section regardless of sudden market vol spikes, improving factor stability.

