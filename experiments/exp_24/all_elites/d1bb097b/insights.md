# Factor `d1bb097b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`78b292fa`; explore=`0665c989`; inspirations=`cad0125d`, `be7118c7`

## Why this mutation
I am introducing a liquidity-conditioned mechanism via abnormal turnover to improve idiosyncratic alpha capture, while simultaneously increasing smoothing windows to address high turnover regularizers. This hybrid approach balances the need for more diverse alpha sources with the structural constraint of minimizing signal churn.

## Insights used
- strategy_mutation[beneficial][high]: Turnover is high (24.8) compared to the target (<10). The DECAYLINEAR smoothing (240/480 bars) is too reactive; introduce a longer-horizon trend component or increase the weight of the SMA.
- strategy_mutation[beneficial][high]: Introduce a liquidity-conditioned mechanism (e.g., Amihud or turnover-volume interaction) to replace part of the trend_consistency weight; currently the B2 book is underperforming (b2_net_pnl = -0.037).
- strategy_mutation[beneficial][medium]: The beta-residual return (res_ret) is a core component. The current 60-bar REGBETA estimation is prone to noise. Try a 120-day window to improve stability and reduce ranking churn.

## Concrete changes from the parent
1. **Extended REGBETA estimation window from 60 to 120 bars.** — Longer estimation windows for beta reduce noise in residual calculations, leading to more stable idiosyncratic alpha signals and lower ranking churn.
2. **Integrated abnormal turnover signal as a liquidity-conditioned mechanism.** — By replacing part of the trend consistency weight with a liquidity anomaly (turnover/mean turnover), we capture liquidity-driven alpha and improve the performance of beta-neutral (B2) book strategies.
3. **Increased smoothing windows for DECAYLINEAR from 240/480 to 360/720 bars.** — Expanding the decay windows reduces signal volatility, aligning the turnover closer to the 10-annual-turnover target and mitigating the impact of the turnover penalty.

