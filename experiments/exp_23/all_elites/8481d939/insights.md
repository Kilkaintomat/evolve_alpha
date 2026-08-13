# Factor `8481d939` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`07b329d7`; explore=`cc1ad0b4`; inspirations=`d01b05a3`, `306d1667`

## Why this mutation
This mutation preserves the high-performing residual momentum core while diversifying into macro-adaptive and liquidity-aware mechanisms to reduce style correlation. We introduced BRENT-volatility scaling, abnormal volume (Relative Turnover) identification, and a trend-persistence filter to improve signal quality and reduce turnover.

## Insights used
- High style correlation (0.921) indicates the model is a residual-momentum clone. Shift mechanism to macro-conditional tilts (e.g., USDRUB or Brent beta) to improve diversity.
- The vwap_signal uses raw value ranking. Change this to a rank-normalized measure of 'Relative Turnover' (Volume / 60-day Median Volume) to identify abnormal liquidity shocks versus persistent volume.
- Introduce a cross-sectional lead-lag factor using lagged market return (mkt.shift(1)) interacted with individual stock beta to capture slow info diffusion.

## Concrete changes from the parent
1. **Integrated BRENT crude oil volatility as a secondary macro-regime dampener.** — Adding BRENT volatility to the existing USDRUB adjustment provides a more comprehensive macro-tilt, filtering signals when broader structural commodity risks are elevated, thus stabilizing the RankIC.
2. **Replaced raw value ranking with relative turnover (volume / 60-day median).** — Normalizing volume relative to its own recent history isolates 'abnormal' liquidity shocks, which are more predictive of microstructure reversals than raw ruble turnover.
3. **Added a lead-lag interaction between lagged market returns and individual stock betas.** — Interaction terms capture information diffusion delays across the cross-section, diversifying the signal away from pure momentum and improving RankICIR by identifying early-movers.

