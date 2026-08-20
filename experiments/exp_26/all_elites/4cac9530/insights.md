# Factor `4cac9530` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1f604913`; explore=`7d0504f1`; inspirations=`64f9e0b9`, `4f3dfe47`

## Why this mutation
I integrated abnormal volume as a microstructure liquidity signal to diversify the momentum-heavy strategy while increasing the EMA window to 250 bars to reduce signal turnover as suggested by the beneficial strategy mutation insights. This balanced approach preserves the proven beta-neutral mechanism while explicitly targeting the harmful high-turnover signature noted in the lineage.

## Insights used
- Turnover is high (138.4) dragging on fitness. Increase EMA window (10) on momentum or use DECAYLINEAR for slower signals to reduce turnover cost (signal_turnover_ann).
- Current signal relies on price-based metrics. Integrate volume-based metrics like abnormal volume (volume / EMA(volume, 60)) to capture liquidity-driven reversals.
- The signal turnover (203.9) is excessive, reducing net fitness. Increase the EMA window from 150 to 250+ bars or apply stronger rank-based smoothing to improve rank_icir.

## Concrete changes from the parent
1. **Increased EMA smoothing window to 250 bars for all signals.** — Extending the smoothing window significantly reduces high-frequency noise and lowers the annual signal turnover penalty, which was a documented drag on fitness in the lineage.
2. **Integrated an abnormal volume multiplier (Volume / EMA(Volume, 60)) into the final signal construction.** — Adding volume-based microstructure metrics creates a more robust signal that captures liquidity-driven price reversals, diversifying away from sole reliance on price-based momentum.

