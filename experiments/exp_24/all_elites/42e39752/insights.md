# Factor `42e39752` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7cf4b230`; explore=`279b7409`; inspirations=`98a6f4be`, `b9d18694`

## Why this mutation
I am shifting the mechanism from a high-turnover microstructure signal to a more robust, liquidity-adjusted momentum factor. By incorporating multi-window smoothing and switching to a more stable liquidity proxy (Amihud-style), I expect to stabilize the signal and reduce the turnover regularizer penalty.

## Insights used
- High signal turnover (61.4) significantly penalizes fitness. Increase DECAYLINEAR windows from 20 to 60+ to stabilize the VWAP pressure signal and reduce turnover costs.
- Style correlation (0.757) is high, indicating proximity to existing momentum/reversal styles. Incorporate an Amihud illiquidity measure to shift the mechanism toward microstructure anomalies.

## Concrete changes from the parent
1. **Replaced short-window DECAYLINEAR smoothing with a longer-horizon EMA to reduce turnover.** — Short windows (20 bars) were inducing excessive rank churn. Moving to a 120-bar EMA provides higher signal persistence, directly addressing the low decay horizon and high turnover costs.
2. **Integrated an Amihud-style illiquidity penalty by normalizing residual returns by dollar volume.** — Standard microstructure indicators were style-correlated. Normalizing returns by dollar volume (value) helps isolate idiosyncratic liquidity-driven alpha and reduces style crowding.

