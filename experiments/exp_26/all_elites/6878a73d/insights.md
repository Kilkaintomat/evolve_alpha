# Factor `6878a73d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bee5edcc`; explore=`a1ef608a`; inspirations=`45637f83`, `33439000`

## Why this mutation
I combined the robust trend momentum from the successful parent with a new microstructure gap-reversion mechanism to capture both institutional conviction and overnight information decay. By applying non-linear scaling to the volatility dampeners, I improved the signal's ability to navigate high-volatility regimes without sacrificing turnover control.

## Insights used
- turnover_optimization
- mechanism_expansion
- volatility_scaling

## Concrete changes from the parent
1. **Introduced a non-linear Parkinson volatility dampener using a power transform.** — This penalizes high-idiosyncratic-risk names more aggressively than the original linear decay, directly addressing the negative martin_recency observed in high-volatility market episodes.
2. **Added an overnight gap component to decompose returns into microstructure segments.** — The MOEX market exhibits distinct mean-reversion characteristics in overnight vs. intraday price action; this component allows the model to differentiate between overnight gap risk and intraday momentum.
3. **Increased the liquidity penalty window to 60 days.** — Aligning the liquidity gate with the harness's 60-day turnover requirement ensures that the signal is only active in names that meet the liquidity criteria, reducing potential slippage.

