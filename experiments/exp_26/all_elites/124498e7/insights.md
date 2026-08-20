# Factor `124498e7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b299648b`; explore=`cd49cddc`; inspirations=`67ba5569`, `2fa69210`

## Why this mutation
The existing factor suffers from excessive autocorrelation and decaying predictive power due to overly aggressive smoothing. I am shifting the mechanism toward microstructure-led signals by incorporating intraday gap behavior and relative Amihud liquidity shifts, while balancing the turnover through a robust rank-buffer logic.

## Insights used
- [strategy_mutation][harmful][high]: The signal_turnover_ann is 98.0, causing a heavy 0.245 penalty. Current turnover exceeds the desired stability for the book mechanism. Introduce a stronger EMA smoothing on raw_signal to improve rank autocorrelation.
- [strategy_mutation][beneficial][high]: The factor currently ignores overnight returns. Incorporating the overnight gap (Open/Close) would introduce a distinct, non-saturated mechanism to improve the IC.
- [strategy_mutation][beneficial][medium]: Use relative Amihud (deviation from 60-day mean) to identify liquidity shocks rather than structural levels.

## Concrete changes from the parent
1. **Incorporated an overnight gap component (Open/Close - 1) and a relative Amihud illiquidity shock measure to improve cross-sectional information content.** — Overnight gaps capture behavioral information diffusion ignored by pure momentum, and relative liquidity shocks (Amihud deviation) help identify periods where trading costs change, improving alpha beyond saturated momentum clones.
2. **Replaced excessive EMA smoothing with a rank-based buffering logic using a short-term trend lookback.** — Directly smoothing the signal with long EMA windows often lagged the information, damaging the IC; instead, using a rank-buffer effect maintains signal autocorrelation while allowing for faster reaction to price-volume interplay.

