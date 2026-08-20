# Factor `02d3cb03` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`b56eb511`; explore=`08c06cd6`; inspirations=`8c375afa`, `646b3b32`

## Why this mutation
The existing strategy failed due to signal noise and high turnover. I replaced the fragile rank-based comparison with a robust liquidity-momentum hybrid that utilizes volume-price divergence (using 60-day turnover) to capture institutional accumulation, and significantly increased smoothing to align with 250-bar liquid universe stability.

## Insights used
- [strategy_mutation][harmful][high]: The current factor uses a LESS operator on two RANK-transformed signals, which effectively destroys the cross-sectional signal strength and information content.
- [signal_decay][harmful][high]: IC decay horizon is 1.0, indicating the signal is essentially noise. The turnover is very high (110.2). Increase the DECAYLINEAR windows significantly to capture structural slow-moving trends.
- [mechanism_change][neutral][medium]: The strategy uses price-range based noise (high-low/vwap). Switch to a liquidity-based mechanism like Amihud illiquidity or volume-price divergence, which are underexplored and better suited for the MOEX environment.

## Concrete changes from the parent
1. **Replaced the brittle rank-comparison logic with a robust liquidity-momentum integration.** — The original used LESS(rank_a, rank_b), which truncated the signal space. The new approach uses a continuous interaction of price momentum and turnover-based liquidity, yielding a more informative cross-sectional ranking.
2. **Increased signal smoothing through DECAYLINEAR and longer lookback windows (60 days).** — Short-term noise was causing excessive turnover and zero persistence. Longer windows filter idiosyncratic volatility and ensure the signal aligns with the structural traits of liquid MOEX stocks.

