# Factor `5b7044a8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`90b6f0ab`; explore=`4f4f2a0d`; inspirations=`8a49ffde`, `77a86814`

## Why this mutation
I addressed the high turnover and decay issues of the parents by introducing a volume-price interaction mechanism combined with exponential smoothing. By moving from binary logic to a continuous normalized spread and incorporating a beta-neutrality tilt, the new factor is designed to capture structural alpha while minimizing transaction costs.

## Insights used
- Factor turnover is excessive (202.5 annualized); the signal decays immediately (decay horizon=1.0).
- Introduce a bias toward low-beta stocks by multiplying the signal by (1 - abs(REGBETA(ret, mkt_ret, 250))), reducing sensitivity to market regime changes.
- The current mechanism relies on a binary (lhs < rhs) indicator, causing excessive turnover.

## Concrete changes from the parent
1. **Replaced binary conditional logic with a continuous, cross-sectionally normalized signal.** — Binary signal triggers create high turnover and noise. A continuous ZSCORE-based spread allows for smoother ranking and better integration with volume-weighted liquidity measures.
2. **Implemented a low-beta tilt using a trailing 250-bar REGBETA regression.** — Multiplying the signal by (1 - abs(beta)) reduces sensitivity to high-beta market noise, which is a known beneficial refinement for MOEX market regimes where low-beta stocks often exhibit more stable idiosyncratic alpha.
3. **Applied exponential smoothing (EMA) to the final signal.** — EMA stabilizes the signal over time, directly counteracting the excessive turnover (106-200+) identified in the parent programs and improving the signal decay horizon.

