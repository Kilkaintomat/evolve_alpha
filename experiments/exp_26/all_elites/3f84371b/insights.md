# Factor `3f84371b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5679cff1`; explore=`3ae71d4f`; inspirations=`48bf0958`, `7f4bcf43`

## Why this mutation
I am integrating a regime-aware volatility gate using a broader Parkinson window to stabilize performance, while modifying the core alpha mechanism to leverage signed volume-price correlation instead of noisy mean reversion. This addresses the high turnover and inconsistent recency performance noted in both parent lineage and programmatic insights.

## Insights used
- High turnover (27.5) hurts fitness via turnover_reg (0.069). Current signal uses DECAYLINEAR(20). Increase decay length or apply heavier smoothing to lower signal_turnover_ann below 15.
- The negative martin_recency (-1.90) indicates inconsistent performance across time. Replace the macro_gate with a regime-aware switch based on RUONIA or Brent trend to improve recency consistency.
- The RSI-like 'close/vwap - 1' component competes with trend. Replace the microstructure reversion logic with 'signed volume-price correlation' to better leverage price-volume interplay data.

## Concrete changes from the parent
1. **Replaced short-term microstructure reversion with a signed volume-price correlation component.** — Standard close/vwap mean reversion often conflicts with trend momentum. Signed volume-price correlation acts as a more robust signal of directional conviction rather than just noise, improving the overall alpha signal-to-noise ratio.
2. **Extended signal decay and introduced a Brent-based regime-aware macro switch.** — Increasing DECAYLINEAR windows from 20 to 60 days lowers signal churn (turnover), while a macro gate based on Brent trends provides a structural reason for the factor to adapt to different market regimes, improving recency consistency.

