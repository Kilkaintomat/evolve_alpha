# Factor `cb562678` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`2637fe20`; explore=`abbe9ffa`; inspirations=`900f0de6`, `c318abb5`

## Why this mutation
I integrated an overnight return gap component and applied cross-sectional ZSCORE normalization to the abnormal volume signal to stabilize its impact across the universe. These changes address the identified rigidity and sensitivity issues, aiming to improve RankIC and signal quality by better capturing microstructure information.

## Insights used
- [strategy_mutation][beneficial][medium]: The abnormal volume signal uses log(vol/ema(vol,20)). This is highly sensitive to liquidity spikes. Incorporate a cross-sectional ZSCORE to normalize impact across the universe and prevent outlier dominance.
- [strategy_mutation][beneficial][high]: The current mechanism is a hybrid of momentum and liquidity. Introduce an overnight gap component (open/prev_close) to capture microstructure information, which is currently ignored by the end-of-day close/vwap metrics.
- [threshold_tuning][beneficial][medium]: The factor score distribution likely lacks tails, evidenced by low RankIC (0.019). Apply SCALE(raw_signal) before ranking to broaden the distribution and enhance separation between the top and bottom deciles.

## Concrete changes from the parent
1. **Incorporated an overnight return gap component using (open / prev_close) and normalized the abnormal volume signal using cross-sectional ZSCORE.** — Adding the overnight gap captures microstructure information missing from close-only metrics, while ZSCORE normalization prevents liquidity spikes from disproportionately affecting the cross-sectional ranking.
2. **Applied cross-sectional scaling using the SCALE() helper to the final factor.** — Scaling the final factor broadens the distribution of signal scores, which is intended to increase the separation between top and bottom ranked stocks, directly addressing the low RankIC performance.

