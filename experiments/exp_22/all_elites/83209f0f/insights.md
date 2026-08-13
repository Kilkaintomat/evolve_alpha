# Factor `83209f0f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bb91af36`; explore=`f6708fe3`; inspirations=`cd03cd5d`, `8d805f9d`

## Why this mutation
This mutation preserves the macro-conditioned trend mechanism while replacing the short-memory DECAYLINEAR(5) with a robust multi-window EMA structure to improve signal persistence and reduce churn. I added a 60-bar distance-to-high metric to replace the narrow 10-day drawdown penalty, aiming to better capture systemic trend exhaustion and stabilize the Martin ratio.

## Insights used
- [strategy_mutation][harmful][high]: The negative Martin ratio (-2.278) implies high turnover or erratic performance in recent blocks; replace the aggressive 5-day smoothing with a more robust, longer-memory decay to stabilize the signal.
- [strategy_mutation][beneficial][medium]: The drawdown penalty based only on 10-day returns is too narrow; incorporate a longer-term (e.g., 60-bar) 'distance-to-high' metric to better capture systemic trend exhaustion.

## Concrete changes from the parent
1. **Replaced short-memory smoothing (DECAYLINEAR(5)) with a more persistent multi-window EMA blending (20/60) to improve signal stability.** — High turnover and erratic Martin ratios were driven by over-reactivity to daily noise; smoothing with longer-memory EMA windows helps the factor filter out transient price shocks and stay invested in structural trends longer.
2. **Replaced a narrow, short-term (10-day) drawdown penalty with a systemic 60-bar distance-to-high metric.** — Short-term penalties are prone to noise-driven reversals. A 60-bar distance-to-high metric captures trend exhaustion over a more relevant time horizon, which helps the factor differentiate between temporary 'dip' buying and genuine structural breakdowns.

