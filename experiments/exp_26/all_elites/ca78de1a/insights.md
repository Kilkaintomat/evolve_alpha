# Factor `ca78de1a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a0fe1db4`; explore=`d3ce0bd6`; inspirations=`1ed12cfa`, `73319f37`

## Why this mutation
The mutation improves signal responsiveness by replacing the rigid DECAYLINEAR(40) with a more dynamic EMA(20) and introduces a liquidity-sensitive gap-reversal mechanism. This addresses the high turnover cost noted in the lineage while capturing microstructure nuances, aligning the factor more closely with recent high-performing dynamics.

## Insights used
- [strategy_mutation][harmful][high]
- [threshold_tuning][fragile][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced slow decay window with a responsive EMA(20) to reduce signal lag.** — High autocorrelation (0.996) signaled excessive lag; a faster EMA allows the factor to adapt to recent price-volume regime changes while remaining smooth enough to keep turnover manageable.
2. **Integrated a momentum-gated overnight gap reversal signal.** — Isolation of the gap signal using a directional USDRUB trend gate improves alpha quality by conditioning overnight reversals on prevailing macro liquidity regimes.
3. **Replaced multiplicative Amihud filter with a cross-sectional ZSCORE rank interaction.** — Multiplicative factors are prone to noise amplification in wide-spread regimes; cross-sectional ZSCORE normalization ensures the liquidity component acts as a consistent portfolio-wide filter rather than a magnitude-based one.

