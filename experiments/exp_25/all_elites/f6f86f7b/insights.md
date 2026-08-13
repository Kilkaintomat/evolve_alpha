# Factor `f6f86f7b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b1dcc58a`; explore=`3adc06e7`; inspirations=`29172755`, `f4b2baf3`

## Why this mutation
I am combining the robust microstructure pressure mechanism from the high-performing parent with a new overnight gap component to capture non-overlapping information. By applying additive z-score normalization instead of multiplicative scaling, I improve signal robustness against outliers and ensure the factor remains centered and stable across regimes.

## Insights used
- Introduce a 'gap' component (open/close ratio) to capture overnight information.
- A multiplicative approach magnifies outliers. Consider replacing with additive z-score combinations of RANK-transformed signals.
- Expand lookback windows to 20-60 bars to improve signal stability and reduce turnover.

## Concrete changes from the parent
1. **Integrated overnight gap (log(open/close_prev)) as an additive alpha component.** — Overnight information is often uncorrelated with intraday microstructure indicators, providing independent signal alpha and diversifying the ranking.
2. **Replaced multiplicative signal fusion with additive z-score combination.** — Multiplicative interactions amplify extreme values and noise; additive combination via z-score ensures each feature contributes proportionally without skewing the distribution.
3. **Increased lookback for liquidity and divergence metrics to 60 days.** — Short windows are noisy in MOEX; 60-day windows provide a more stable estimate of abnormal volume and price pressure, resulting in lower turnover.

