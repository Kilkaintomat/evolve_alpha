# Factor `84cc6e5e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7e87178e`; explore=`21ad211f`; inspirations=`7db9a610`, `126ee3a3`

## Why this mutation
The previous mechanism suffered from high turnover due to short lookback windows and excessive noise within the composite signal. I introduced a 60-day Parkinson-normalized trend component to provide a stable, long-term signal foundation and increased the overall decay window to 20 days to improve turnover performance while maintaining responsiveness.

## Insights used
- turnover_optimization
- strategy_mutation
- volatility_scaling

## Concrete changes from the parent
1. **Increased composite signal smoothing by adjusting the DECAYLINEAR window from 5 to 20 days.** — High turnover (121.6) penalty in the parent indicates that the signal was overly responsive to high-frequency noise. Increasing the decay window stabilizes the factor ranking, directly reducing the turnover regularizer.
2. **Integrated a 60-day Parkinson range-normalized trend component into the composite signal.** — The original trend component was limited to 15 days, making it vulnerable to short-term regime noise. Adding a 60-day component provides a more persistent idiosyncratic momentum proxy, which improves RankIC persistence and style diversification.
3. **Implemented Parkinson range volatility normalization across trend components.** — Scaling by volatility ensures that the composite signal is not dominated by high-volatility regimes where mean reversion or trend noise might be exaggerated. This robustifies the signal against cross-sectional volatility variations.

