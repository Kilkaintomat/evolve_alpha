# Factor `cdf38d80` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`63cc1482`; explore=`57160801`; inspirations=`88afc093`, `a9afc4a3`

## Why this mutation
To address the excessive signal turnover and low RankIC, I replaced the simple additive reversal model with a volume-conditioned price-pressure mechanism. This mechanism incorporates Amihud-style liquidity friction to weight the reversal signal, creating a more robust, style-distinct factor that should better persist across regimes.

## Insights used
- mechanism_diversification
- turnover_optimization
- alpha_decay_adjustment

## Concrete changes from the parent
1. **Replaced simple additive reversal with a volume-weighted liquidity friction measure.** — Simple price reversals are prone to noise and high turnover. By weighting the reversal signal by an inverse Amihud liquidity measure, we prioritize reversals in names where price moves are more likely driven by liquidity shocks rather than fundamental information, enhancing signal quality.
2. **Increased EMA smoothing window from 20 to 60 bars.** — The previous 20-bar window resulted in excessive churn (910.3 turnover). A 60-bar window aligns better with the 250-bar history requirement and improves rank autocorrelation, reducing the turnover regularizer drag.

