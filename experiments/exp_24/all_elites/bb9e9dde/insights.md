# Factor `bb9e9dde` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7def41d8`; explore=`d4c3c87e`; inspirations=`f0519a21`, `2bcc0764`

## Why this mutation
The previous code was overly reliant on a very slow (300-day) EMA that killed signal responsiveness, resulting in near-zero RankIC. I have reduced the smoothing window to increase responsiveness, introduced a more robust beta-neutralization method using rank-standardization, and replaced the binary-like regime filter with a smoother, linear-scaled trend indicator.

## Insights used
- [strategy_mutation][rigid][high]: The current alpha uses a heavy 300-day EMA, resulting in extremely high rank autocorrelation (0.998). While this minimizes turnover, it leads to a very slow information decay (ic_decay_horizon_raw 2.4).
- [strategy_mutation][harmful][high]: The beta-neutralization step (resid_alpha = raw_signal - beta.shift(1) * mkt_ret) is likely mathematically incorrect as it subtracts a return value from an alpha signal. Use market-neutral rank-standardization instead.

## Concrete changes from the parent
1. **Reduced EMA smoothing window from 300 to 45 days to balance turnover costs with signal responsiveness.** — Extremely long EMA windows (300 days) cause nearly static rankings; shortening this improves the information decay horizon and allows the signal to react to new market data.
2. **Replaced return-subtraction beta-neutralization with cross-sectional rank-standardization of the residual signal component.** — Subtracting raw returns directly from an alpha signal is dimensionally inconsistent. Rank-standardization keeps the signal cross-sectionally stable and properly neutralizes market factor exposure.
3. **Introduced a linear-scaled market regime filter instead of a tanh-based step function.** — Aggressive non-linear functions like tanh turn filters into binary switches, causing signal instability; linear scaling provides a smoother modulation of signal strength.

