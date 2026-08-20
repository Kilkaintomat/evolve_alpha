# Factor `ad4747c2` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`710e4425`; explore=`f8f6e491`; inspirations=`595e7fa7`, `88f744ca`

## Why this mutation
The model suffered from high style correlation and excessive turnover. I replaced the fragile 360-day momentum with a liquidity-aware microstructure mechanism (Amihud shock) and integrated a regime-aware volatility filter to stabilize ranking and reduce churn, aiming to fix the poor B2 PnL and high turnover.

## Insights used
- strategy_mutation [harmful] [high]: The factor has high turnover (signal_turnover_ann=53.6) and high rank autocorrelation (0.948), yet negative B2 PnL.
- strategy_mutation [beneficial] [high]: Amihud liquidity proxy is missing. Combining the Corwin-Schultz spread with a 60-day median turnover ratio could refine liquidity-based alpha.
- strategy_mutation [rigid] [medium]: The current model uses 360-day decay for momentum. Given the low ICIR, this window is likely capturing stale trends.

## Concrete changes from the parent
1. **Replaced long-window residual momentum with a combination of Amihud liquidity shocks and microstructure spread proxy.** — Longer momentum windows in this regime were capturing stale trends, causing high turnover and autocorrelation; shifting to high-frequency liquidity indicators captures persistent cross-sectional microstructure anomalies.
2. **Implemented an adaptive, volume-weighted volatility gate, replacing the static 60-day decay window.** — Static gates failed during periods of rapid regime shifts; volume-weighting the volatility proxy aligns the signal with liquidity-implied risk.

