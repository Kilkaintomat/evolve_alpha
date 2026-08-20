# Factor `70cab768` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1103373a`; explore=`29172755`; inspirations=`a743589a`, `6d2b8235`

## Why this mutation
I have replaced the high-frequency, unstable OHLC rank-based mechanism with a dual-component signal focusing on price-volume divergence and idiosyncratic momentum. By incorporating abnormal turnover and a long-window decay, the design enforces structural persistence and addresses the high signal-turnover penalties observed in the parent.

## Insights used
- The factor utilizes a 60-day momentum signal which is saturated in current literature. Transition towards microstructure-based signals like Corwin-Schultz spread or Amihud liquidity proxies to increase OOD performance.
- Factor turnover is 13.1, exceeding the target of 10. Increase the DECAYLINEAR window from 60 to 90-120 to dampen churn and improve the fitness score via reduced turnover regularization costs.
- The current formula relies on complex OHLC rank differences that yield low IC. Pivot to a simpler price-volume interplay mechanism, such as abnormal turnover (turnover / TS_MEAN(turnover, 60)) or price-vwap divergence.

## Concrete changes from the parent
1. **Implemented abnormal turnover as a liquidity-conviction weight (turnover / TS_MEAN(turnover, 60)).** — Abnormal volume acts as a proxy for information arrival; filtering price trends by abnormal turnover increases the signal's structural validity, as high-volume trends are more persistent than low-volume ones.
2. **Increased the DECAYLINEAR smoothing horizon to 120 bars.** — Expanding the decay window directly addresses the signal-turnover penalty by forcing the ranking to respond only to prolonged structural shifts rather than transient daily noise, thereby reducing churn.
3. **Integrated an idiosyncratic momentum component using beta-residualized returns.** — Subtracting market-beta from return ensures the signal captures stock-specific information (idiosyncratic skill) rather than merely riding market movements, which improves the beta-neutral book metrics.

