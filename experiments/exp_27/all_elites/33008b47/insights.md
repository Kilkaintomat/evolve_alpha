# Factor `33008b47` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d0303cbe`; explore=`b7ab7713`; inspirations=`64e2198e`, `ad78ddf9`

## Why this mutation
The signal was improved by introducing non-linear interaction terms via rank-based scaling and prioritizing faster-reacting flow metrics. I balanced the high turnover penalty by replacing the 60-bar EMA with a more adaptive, regime-aware decay mechanism to ensure the alpha captures microstructure shifts without redundant churn.

## Insights used
- strategy_mutation
- policy_bias_optimization
- matrix_reinitialization

## Concrete changes from the parent
1. **Replaced linear signal combination with a rank-based interaction architecture, specifically using RANK(vwap_pressure + gap) * RANK(flow_conviction).** — Linear combinations often misrepresent the interaction between price-gap anomalies and institutional conviction. Rank-based interaction ensures consistent contribution from each component regardless of their absolute scalar range, which prevents one volatile component from dominating the signal.
2. **Shortened the flow_conviction correlation window to 10 bars and introduced a regime-sensitive adaptive weighting for the volume-price interaction.** — Shorter windows allow for faster responsiveness to transient institutional flow, while adaptive weighting helps filter out noisy periods, balancing the trade-off between the high turnover penalty and stagnant signal decay.

