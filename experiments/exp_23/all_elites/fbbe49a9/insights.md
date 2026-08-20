# Factor `fbbe49a9` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`342929e0`; explore=`c60b8228`; inspirations=`6b0a8eb3`, `e7ca59a4`

## Why this mutation
I am introducing a dynamic turnover-relative microstructure friction metric to capture liquidity risk more accurately than the static EMA, while preserving the beneficial gap-alpha and sigmoid liquidity gating structure. These changes target the identified high signal turnover and autocorrelation concerns while diversifying away from the style-crowded momentum component.

## Insights used
- High factor_autocorr_raw (0.911) and signal_turnover_ann (80.9) indicate the signal is too slow, incurring high turnover costs. Reduce EMA smoothing window (currently 5) to increase responsiveness to regime shifts.
- Residual momentum (60-day) is a crowded style (style_max_corr 0.744). Replace or augment this with an Amihud liquidity-beta interaction to differentiate the mechanism from pure momentum clones.
- The Corwin-Schultz spread_proxy uses a generic 20-day EMA. Microstructure frictions are better captured by the cross-sectional ratio of spread to daily turnover. Replace EMA with a turnover-relative metric.

## Concrete changes from the parent
1. **Replaced the generic EMA-based spread proxy with a turnover-relative friction metric: (spread_proxy / (turnover + 1e-9)).** — Microstructure friction is naturally related to liquidity (turnover). Normalizing the bid-ask proxy by turnover makes the penalty adaptive to the specific liquidity of each asset, reducing the penalty for highly liquid names and increasing it for illiquid ones.
2. **Integrated an Amihud liquidity-beta interaction to dampen momentum signals in low-liquidity regimes.** — Momentum is prone to style-crowding. By scaling the momentum component with the liquidity-beta (sensitivity of return to aggregate market-wide liquidity shocks), we avoid crowded momentum trades during periods of systemic liquidity stress.
3. **Reduced the smoothing EMA window from 5 to 3 bars.** — Decreasing the smoothing window improves the signal's responsiveness to rapid regime shifts and microstructure anomalies, helping the model capitalize on short-term price movements before they decay, directly addressing the high turnover and autocorrelation issues.

