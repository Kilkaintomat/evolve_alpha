# Factor `0e616a96` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`227e3649`; explore=`173dd7e2`; inspirations=`3e2c0f94`, `412d13d1`

## Why this mutation
The existing factor is overly rigid and persistent, leading to high turnover and style correlation. By replacing the static 120-day trend with a decayed momentum differential and adding an overnight gap feature, we increase signal responsiveness and introduce a distinct microstructure mechanism that reduces style overlap with momentum proxies.

## Insights used
- strategy_mutation [beneficial] [high]: Factor is overly persistent (autocorr 0.981) leading to high turnover penalties (25.4). Introduce a decay-weighted component or shorter-term mean-reversion to increase signal velocity and reduce rank autocorrelation.
- new_mechanism [beneficial] [high]: Incorporate intraday gap behavior (open/close) or overnight returns. Current mechanism relies solely on price ranges/levels; adding overnight drift would capture distinct micro-information not currently represented.
- policy_bias_optimization [fragile] [low]: Signal uses RANK(micro_reversal) which saturates. Replace with ZSCORE or internal scaling to retain relative magnitude differences between extremes, potentially improving RankIC (0.0105).

## Concrete changes from the parent
1. **Replaced static 120-day trend lookback with a dual-window momentum differential (EMA 20 - EMA 120) to capture trend acceleration.** — Moving from a static lookback to a differential approach isolates the rate of change in price trends, which helps identify momentum regimes more dynamically and reduces the reliance on a single, rigid window.
2. **Incorporated an overnight gap signal (open / prev_close - 1) as a distinct alpha component.** — Overnight price drift provides information distinct from intraday trends, diversifying the mechanism and capturing mean-reversion dynamics common at the market open.
3. **Replaced RANK-based scaling for the microstructure component with ZSCORE to preserve magnitude differences.** — Using ZSCORE over RANK prevents the saturation of signal strength at the extremes, allowing the model to distinguish between mild and severe exhaustion regimes more effectively.

