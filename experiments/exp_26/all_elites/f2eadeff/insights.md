# Factor `f2eadeff` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bee5edcc`; explore=`38133570`; inspirations=`45637f83`, `fbb84f6c`

## Why this mutation
I am integrating a gap-based mean reversion signal to complement the existing volume-weighted momentum and strengthening the liquidity/volatility gates to reduce churn. By adding an overnight-gap component and using a more robust 60-day Amihud-based liquidity penalty, we address the harmful high turnover identified in lineage while preserving the beneficial momentum backbone.

## Insights used
- [turnover_optimization]
- [mechanism_expansion]
- [liquidity_tuning]

## Concrete changes from the parent
1. **Added an overnight gap mean-reversion signal and integrated it into the alpha calculation.** — Overnight returns often exhibit different mean-reversion characteristics than intraday returns in MOEX; integrating this provides a new source of alpha that diversifies the signal beyond pure momentum.
2. **Replaced the 20-day Amihud penalty with a 60-day rolling Amihud penalty.** — Matching the liquidity penalty window to the 60-day pool membership criteria ensures that the penalty better reflects the actual tradability of stocks in the cross-section, reducing unexpected churn for names that are liquid over the long term but volatile in the short term.
3. **Strengthened signal persistence by increasing the decay window and applying a sharper Parkinson volatility gate.** — By increasing the effective decay and using a power-transform on the Parkinson vol-gate, we stabilize the signal against transient noise, which addresses the excess churn identified in lineages.

