# Factor `922e9635` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cfb886b9`; explore=`609673b6`; inspirations=`4b820bda`, `3948bec5`

## Why this mutation
I am shifting the signal mechanism away from purely trend-based momentum toward an integrated microstructure-volatility signal. By using a Corwin-Schultz spread proxy to replace the simple Amihud gate and adding a volatility term structure component, I aim to reduce style crowding and improve recency-weighted consistency.

## Insights used
- [strategy_mutation][beneficial][medium] replace with a more robust Corwin-Schultz spread proxy
- [strategy_mutation][beneficial][medium] Introduce a 'volatility term structure' component
- [policy_bias][fragile][medium] Try using more responsive windows or a non-linear decay function

## Concrete changes from the parent
1. **Implemented Corwin-Schultz spread proxy to measure microstructure friction, replacing the naive Amihud liquidity gate.** — Corwin-Schultz provides a better estimate of bid-ask spreads using daily high/low prices, allowing the model to avoid illiquid, high-cost names more effectively, which is critical for the beta-neutral book's execution.
2. **Integrated a volatility term structure component comparing short-term (10-day) and long-term (60-day) volatility.** — Sudden spikes in short-term volatility relative to long-term trends often precede regime shifts or microstructure stress; penalizing these names improves the martin_recency score by filtering out unstable regimes.
3. **Replaced fixed EMA(5) smoothing with a more responsive non-linear decay structure.** — High signal_turnover_ann was dragging down fitness. A more responsive decay helps the signal adapt to recent market regimes while keeping churn manageable.

