# Factor `d79cdd81` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`f7a6fb16`; explore=`4acd96ac`; inspirations=`3549d991`, `a76e32d1`

## Why this mutation
Used microstructure-based liquidity signals (Amihud-style) and intraday gap analysis to replace the ineffective linear momentum regression. This shifts the mechanism from price-trend persistence (which failed due to redundancy) to systematic liquidity-based risk premia, addressing the low RankIC and high turnover regularizer.

## Insights used
- mechanism_oversimplification
- strategy_mutation
- mechanism_innovation

## Concrete changes from the parent
1. **Implemented an Amihud-inspired liquidity-adjusted reversal signal, replacing pure close-to-close momentum.** — Existing momentum models are saturated; shifting to microstructure-based liquidity metrics (turnover relative to price volatility) captures institutional footprint alpha which is more robust to regime changes.
2. **Integrated an intraday gap reversal component (Open/Close ratio) to capture mean-reversion in microstructure.** — Overnight/intraday gaps provide structural alpha independent of the close-to-close momentum, helping address the low information horizon and lack of directional edge.

