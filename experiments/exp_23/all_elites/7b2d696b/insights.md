# Factor `7b2d696b` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`73ca195a`; explore=`9916ac8f`; inspirations=`9115298b`, `4a667c2a`

## Why this mutation
I introduced an abnormal turnover mechanism to capture institutional flow persistence and simplified the regime-neutrality layer to reduce redundancy. These changes aim to lower signal turnover and improve the stability of the signal by filtering out noise from short-term liquidity gates.

## Insights used
- Introduce a new 'Abnormal Turnover' component: rank(val / ts_mean(val, 252)) to capture institutional flow persistence, distinct from the short-term 20-day liquidity gates currently used.
- Current signal combines multiple gates (liq_gate, regime_gate, regime_mod). The redundancy likely dilutes the signal. Simplify to a single, robust regime-neutrality layer to reduce style correlation (0.698).

## Concrete changes from the parent
1. **Introduced an Abnormal Turnover signal using 252-day relative volume.** — Abnormal turnover often reflects persistent institutional activity rather than market-wide noise, providing a more stable and less style-correlated signal than short-term liquidity gates.
2. **Consolidated regime-neutrality logic into a single multiplicative modulator.** — Replacing multiple overlapping gates (liq_gate, regime_mod, regime_gate) with one combined regime modulator reduces signal redundancy and decreases style correlation, improving overall factor robustness.

