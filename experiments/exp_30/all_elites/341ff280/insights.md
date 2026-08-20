# Factor `341ff280` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`cee72b8c`; explore=`c0574e5b`; inspirations=`82579af3`, `130b06e1`

## Why this mutation
I am synthesizing a liquidity-weighted price-volume interaction factor to address the high-turnover churn of the parent while introducing beta-neutrality and structural microstructure sensitivity. By combining Amihud-style liquidity scaling with price-VWAP deviations, the mechanism captures persistent intraday pressure rather than noisy price movements, aiming to lower turnover while increasing the RankIC stability.

## Insights used
- [turnover_optimization][harmful][high]
- [strategy_mutation][beneficial][high]
- [mechanism_change][neutral][high]

## Concrete changes from the parent
1. **Introduced a liquidity-normalized price-volume interaction factor using Amihud-style turnover weighting to dampen churn.** — High turnover in the parent was driven by raw volume spikes; weighting the price deviation by liquidity (inverse Amihud) ensures that signals only trigger in regimes where price moves are significant relative to volume, naturally smoothing the signal.
2. **Implemented beta-neutralization by subtracting the trailing 250-bar market beta from the return signal.** — The parent suffered from high market sensitivity. Neutralizing the beta ensures the factor captures idiosyncratic microstructure alpha, improving the RankIC against the beta-residual return.

