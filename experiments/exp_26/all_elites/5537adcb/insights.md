# Factor `5537adcb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`07a3beba`; explore=`5da6211e`; inspirations=`5b023ca6`, `856b7297`

## Why this mutation
I am introducing a liquidity-adjusted momentum signal modulated by cross-sectional Brent-beta exposure to replace the brittle USDRUB macro trend. By increasing the smoothing window to 60 days and utilizing ZSCORE-normalized turnover, the signal gains cross-sectional stationarity and structural robustness.

## Insights used
- The momentum signal is weak (RankIC 0.0044). The volume-weighted return calculation `ret * volume` is noisy. Replace with a liquidity-adjusted return via Amihud or direct turnover ratio normalization.
- Replace global macro indicators with cross-sectional macro-beta exposure, specifically sensitivity to Brent or RUONIA innovations.
- Signal turnover is excessive at 45.0 (target <20). The EMA span 10 and 20-day mean are too reactive. Increase smoothing spans to 40-60 bars to reduce turnover and churn.

## Concrete changes from the parent
1. **Replaced simple volume-weighted return with liquidity-adjusted momentum using a turnover-ratio normalized return component.** — Simple scaling by volume adds noise and style bias. Normalizing by local turnover ensures that high conviction moves in liquid settings are prioritized while reducing noise from illiquid regimes.
2. **Integrated cross-sectional Brent-beta exposure to modulate the momentum signal.** — Macro-beta exposure provides a more stable, structural link to the energy-dependent MOEX exchange than simple currency trend indicators, improving sensitivity to systematic shocks.
3. **Increased signal smoothing to a 60-bar EMA span.** — Lowering signal churn to target turnover <20 is critical for reducing cost drag, especially when the signal is built on noisy price-volume interactions.

