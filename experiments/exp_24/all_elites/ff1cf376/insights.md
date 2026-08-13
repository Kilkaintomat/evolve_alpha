# Factor `ff1cf376` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`526c8d38`; explore=`b6f24fdf`; inspirations=`b965ddc5`, `5468d356`

## Why this mutation
The parent program suffers from excessive turnover and negative beta-neutral performance. I introduced an overnight-gap anomaly to decouple from daytime noise and implemented a non-linear Amihud liquidity transformation to better weight liquid names, while simultaneously tightening the Parkinson vol clipping to reduce noise in risk scaling.

## Insights used
- [strategy_mutation][beneficial][medium]: The overnight_gap signal is small (0.15 weight). Since overnight returns often decouple from intraday, consider increasing its weight to explicitly capture the day-open anomaly independent of the daytime price-volume trend.
- [policy_bias_optimization][beneficial][medium]: The factor relies on raw rank of Amihud. Given liquidity is a major factor, consider a non-linear transformation (e.g., negative exponential or power) to give stronger weight to the most liquid names.
- [threshold_tuning][fragile][low]: The log_range clipping (1, 10) for Parkinson vol is too broad and may include outliers. Tighten clipping limits to reduce noise in the volatility scaling denominator.

## Concrete changes from the parent
1. **Implemented non-linear scaling for liquidity factors using an exponential transformation.** — Standard ranking treats all liquid names equally; an exponential transformation of the Amihud rank prioritizes the most liquid names, reducing execution risk and improving signal reliability.
2. **Increased weight of the overnight gap anomaly and narrowed Parkinson volatility clip limits.** — Overnight returns provide an independent alpha source; increasing their weight reduces dependence on noisy daytime trends. Narrowing clip limits removes extreme outliers that distort volatility scaling.

