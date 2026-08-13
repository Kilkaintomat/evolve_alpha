# Factor `f5b2441f` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`79e71138`; explore=`cffca043`; inspirations=`deddb5cc`, `73af7c4d`

## Why this mutation
I have combined the liquidity-weighted microstructure signal from Parent 1 with the intraday/overnight gap decomposition suggested by recent insights. By replacing the noisy instantaneous ratio with a 5-day smoothed moving average and normalizing via cross-sectional ZSCORE, I expect to reduce turnover and increase signal persistence.

## Insights used
- Incorporating overnight vs intraday gaps
- Use EMA over a 5-21 day window to smooth the intraday pressure
- Replace the instantaneous approach with a cross-sectional ZSCORE to normalize output

## Concrete changes from the parent
1. **Decomposed returns into overnight (close-open) and intraday (open-close) components, then smoothed them with a 5-bar EMA.** — Separating these components exploits distinct mean-reversion characteristics in MOEX; smoothing with EMA reduces high-frequency noise and extends the signal decay horizon, lowering turnover costs.
2. **Normalized the final composite factor output using ZSCORE.** — ZSCORE ensures the signal is robust to cross-sectional differences in price and volatility, aligning it with the requirements of the long-only ranking harness.

