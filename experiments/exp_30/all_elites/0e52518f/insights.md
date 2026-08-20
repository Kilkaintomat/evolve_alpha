# Factor `0e52518f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cf3b6caa`; explore=`3439c8da`; inspirations=`88afc093`, `f0a0d89a`

## Why this mutation
The previous microstructure volatility factors were too similar to established style anchors (high style_max_corr). I am shifting to a liquidity-based anomaly by combining volume-weighted turnover with price-range volatility to capture institutional pressure, while using a linear decay to reduce signal churn and regularizer penalty.

## Insights used
- [strategy_mutation][harmful][high]: The signal turnover is extremely high (841.4), destroying fitness. Replace the EMA(20) with a stronger low-pass filter or use DECAYLINEAR to enforce lower signal churn.
- [mechanism_design][neutral][high]: Current signal (vw/c - 1) is a basic VWAP divergence. Introduce volume-weighted turnover relative to a moving average (e.g., turnover/TS_MEAN(turnover, 60)) to detect abnormal liquidity events.
- [strategy_mutation][beneficial][medium]: The signal is too reactive. Incorporate a rolling Parkinson range (high/low) as a denominator to scale the signal by intraday volatility, reducing noise in the cross-section.

## Concrete changes from the parent
1. **Replaced EMA smoothing with DECAYLINEAR(60) to provide a more robust, long-memory signal filter.** — EMA smoothing was insufficient to control churn, leading to high turnover penalties; DECAYLINEAR provides a more persistent signal memory that reduces frequent rank shuffling.
2. **Integrated abnormal turnover (turnover / 60-day mean) as a liquidity confirmation mechanism.** — This distinguishes between random price noise and volume-backed liquidity events, helping to improve RankIC and reduce correlation with simple vol-only factors.
3. **Scaled the signal by the inverse of the Parkinson volatility range.** — Normalizing by range-based volatility dampens the signal on excessively noisy days, preventing the factor from over-reacting to microstructure spikes that are likely just volatility.

