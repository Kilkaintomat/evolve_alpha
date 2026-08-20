# Factor `05d678b1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1606eedb`; explore=`65738401`; inspirations=`09e4f087`, `2e7d0e0a`

## Why this mutation
The factor currently suffers from high turnover and poor signal persistence, likely due to a mismatch between trend and liquidity horizons. By aligning the residual trend (63d) and liquidity shock (63d) windows and introducing a volume-price microstructure pressure metric, I expect to improve RankIC and stabilize the signal while reducing turnover reliance.

## Insights used
- The factor has high autocorrelation (0.979) and low IC (0.019). The 40-bar smoothing in `final_signal` is likely too aggressive.
- The residual momentum uses 63d. Given the 126d liquidity window, these horizons are mismatched.
- Introducing a 'volume-weighted' price pressure metric, like (close - vwap) / close, could provide a more direct microstructure signal to improve IC.

## Concrete changes from the parent
1. **Harmonized technical horizons for residual momentum and liquidity shock to 63 bars.** — Aligning data windows reduces phase mismatch between momentum and microstructure components, helping the model capture concurrent trends and frictions more accurately.
2. **Introduced a VWAP-deviation microstructure component.** — VWAP-deviation (close / vwap - 1) captures short-term price pressure relative to institutional execution prices, which is a structural anomaly distinct from simple momentum.
3. **Reduced final signal smoothing window to 20 bars and exponent to 1.2.** — A smaller smoothing window increases responsiveness to recent market regime shifts, while a lower exponent preserves cross-sectional distribution variance before ranking.

