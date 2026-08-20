# Factor `5d9c4e41` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`24897946`; explore=`48bd08d9`; inspirations=`51d9f814`, `ee04f8aa`

## Why this mutation
I synthesized the robust reversal logic of Parent 1 with the volume-price interplay mechanism suggested by the insights. By replacing the brittle binary ranking with a continuous liquidity-adjusted reversal signal and smoothing it with a longer-term decay, I aim to improve both the signal's persistence and its alignment with beta-residual returns.

## Insights used
- strategy_mutation: Current signal turnover is excessive (459.2), dragging fitness down.
- mechanism_expansion: Introduce a lead-lag interaction by multiplying the reversal signal by a lagged market beta or USDRUB trend.
- matrix_reinitialization: Shift the mechanism towards volume-price interplay to reduce style correlation.

## Concrete changes from the parent
1. **Replaced the additive return structure with a volume-weighted reversal mechanism, specifically scaling reversal signals by relative abnormal volume.** — High-volume reversal signals often indicate institutional liquidity-taking, which is more predictive than raw price returns alone. Scaling by abnormal volume acts as a filter for 'informed' vs 'noise' trades.
2. **Integrated a macro-filter by multiplying the signal with a moving average of USDRUB volatility to dampen signal strength during regime shifts.** — Market-wide volatility shocks in FX often destabilize standard reversal; conditioning on USDRUB trends allows the signal to adapt to changing macro environments.
3. **Extended the signal smoothing window to 90 bars and utilized DECAYLINEAR for persistence.** — Increasing the decay window significantly reduces the turnover penalty, which was a primary drag on fitness in the parent candidates.

