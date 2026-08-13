# Factor `fa22de3e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`55e4bfdf`; explore=`8d49ab97`; inspirations=`c1e1f625`, `12ee5c23`

## Why this mutation
This model blends the short-term price-volume interplay of Parent 1 with the stability-enhancing continuous ranking mechanism suggested by Parent 2. By replacing the brittle boolean logic with continuous rank differences and incorporating abnormal turnover to capture institutional flow shocks, we aim to improve RankIC stability and lower turnover-driven performance erosion.

## Insights used
- [strategy_mutation] (beneficial) (high): The factor exhibits high turnover (145.8) leading to a significant penalty. Increase the windows (e.g., to 20-40) or add DECAYLINEAR to smooth signals and lower turnover, improving fitness.
- [mechanism_expansion] (beneficial) (high): The current mechanism is a short-term price-volume interplay. Adding an overnight component (open/close ratio) would improve signal diversity and decouple from the saturated volume-based reversal category.
- [strategy_mutation] (beneficial) (medium): Current indicator uses a boolean condition (t1 < t2), creating discrete steps. Changing to a continuous difference (t1 - t2) often improves RankIC stability and reduces noise in ranking orders.

## Concrete changes from the parent
1. **Transition from discrete boolean ranking logic to continuous differences of normalized indicators.** — Boolean conditions create hard boundaries that lead to rank instability and high turnover. Using continuous differences allows for a more granular ranking of securities, which improves RankIC stability.
2. **Integration of an overnight momentum component (open/close ratio) into the price-volume interplay.** — Overnight price action often contains information distinct from intraday trading. Combining this with volume shocks captures institutional behavior more effectively than raw volume ranks.
3. **Smoothing of inputs using DECAYLINEAR to improve rank autocorrelation.** — High churn is penalized heavily; applying a decay-weighted smoothing to the signal inputs reduces noise and keeps rank autocorrelation closer to the target of 0.9.

