# Factor `8f6d4011` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`9f98c5bd`; explore=`3c7456ef`; inspirations=`79743b89`, `716cb3e1`

## Why this mutation
I am modifying the trend component to use a more robust, liquidity-aware volume weighting and reducing the microstructure weight to mitigate excessive churn. These changes address the high signal turnover and poor Martin recency noted in the lineage while preserving the successful multi-component blending mechanism.

## Insights used
- High signal turnover (245) causes a heavy turnover regularizer penalty (0.612). The factor reacts too fast; increasing the EMA window for 'trend' and 'micro_reversion' will lower turnover and improve net fitness.
- The microstructure component (close/vwap - 1) is currently a 0.3 weight drag. Mean reversion patterns in MOEX often perform better during high-volatility regimes; modulate this weight by a volatility-regime indicator.
- Integrate a liquidity-adjusted volume signal (e.g., Amihud illiquidity or turnover-scaled volume) to replace the simple volume ratio.

## Concrete changes from the parent
1. **Implemented a liquidity-adjusted volume weight for momentum components.** — Replacing simple volume ratios with an Amihud-based liquidity filter ensures momentum signals are only captured in liquid regimes, reducing noise and improving signal persistence.
2. **Reduced microstructure reversion weight and modulated it by volatility.** — Lowering the static weight of microstructure signals and scaling them by the Parkinson volatility ensures we only lean into reversion when volatility regimes provide meaningful mean-reversion alpha, preventing churn in quiet markets.

