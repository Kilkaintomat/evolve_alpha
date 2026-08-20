# Factor `767b1238` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`66b503d3`; explore=`d740ca76`; inspirations=`9f51479c`, `891fe145`

## Why this mutation
I am preserving the robust structural components of the high-fitness parent (beta-residualization, volatility scaling, microstructure signals) while integrating the liquidity-exhaustion and overnight-gap mechanisms suggested by the exploration insights. This hybrid approach maintains the stable ranking needed for low turnover while adding independent predictive features to improve the information horizon.

## Insights used
- Factor turnover is excessive (77.4 vs <10 target). The decay_linear window (60) is too short for a low-churn signal. Increase the decay window significantly to 120-250 to stabilize ranking.
- Introduce a dynamic interaction with volume-weighted turnover (turnover / TS_MEAN(turnover, 60)) to detect abnormal liquidity exhaustion.
- Introduce an overnight gap component (open/close delta). The current close-to-close structure ignores the information contained in the overnight gap, which is a structural feature of the MOEX hourly grid.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window to 250 bars to force long-term signal persistence and reduce turnover costs.** — High churn is the primary drag on fitness; lengthening the memory of the signal stabilizes the ranking and reduces the turnover penalty, allowing the factor to remain in the market without constant re-execution.
2. **Integrated an abnormal turnover ratio (turnover / rolling mean turnover) as a liquidity conditioning factor to suppress signals during periods of low activity.** — Abnormal volume/turnover helps identify when price movements are driven by temporary liquidity imbalances, allowing the model to filter for more robust, institutionally-driven regimes.
3. **Incorporated an overnight gap component, normalized by a 60-bar volatility measure, into the idiosyncratic signal.** — The overnight gap contains unique information not present in close-to-close returns; normalizing it by volatility ensures that the gap signal does not dominate simply due to high-variance days.

