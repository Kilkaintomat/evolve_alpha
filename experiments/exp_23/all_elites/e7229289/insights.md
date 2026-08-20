# Factor `e7229289` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7163e5d4`; explore=`b494b428`; inspirations=`7e1614de`, `898cdadf`

## Why this mutation
The factor suffers from extreme persistence and low responsiveness due to long rolling windows. I am improving responsiveness by replacing the static EMA(40) with a shorter, regime-adaptive DECAYLINEAR(20) and introducing a non-linear scaling of VWAP pressure to better capture institutional momentum.

## Insights used
- strategy_mutation[beneficial][high]: High factor_autocorr_raw (0.978) and signal_turnover_ann (16.0) exceed the 10x target. The EMA(40) is too slow; reduce smoothing window to improve RankIC capture while monitoring turnover penalty.
- strategy_mutation[beneficial][medium]: The vwap_pressure component is currently linear. Introduce a non-linear scaling (SIGNEDPOWER) to better discriminate between moderate intraday drift and extreme institutional supply/demand shocks.

## Concrete changes from the parent
1. **Shortened smoothing window and switched from EMA to DECAYLINEAR for improved responsiveness; specifically changed EMA(40) to DECAYLINEAR(20).** — The previous EMA(40) was overly persistent (autocorr ~0.98), causing the signal to lag behind market shifts. Reducing the window and utilizing linear decay improves the information horizon (RankICIR recency).
2. **Applied non-linear scaling to VWAP pressure using SIGNEDPOWER to amplify signals from extreme institutional supply/demand shocks.** — VWAP pressure represents institutional conviction, which is often non-linear; scaling this with a power function helps the factor prioritize high-impact trades over noise.

