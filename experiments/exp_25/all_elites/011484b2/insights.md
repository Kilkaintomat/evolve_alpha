# Factor `011484b2` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`cffca043`; explore=`79e71138`; inspirations=`deddb5cc`, `73af7c4d`

## Why this mutation
I am combining the microstructure-aware liquidity conviction (volume weighting) with a robust, slower-moving trend signal to address the high turnover identified as harmful. By replacing the noisy intraday pressure with a 20-day trend signal scaled by relative volume volatility, I aim to smooth the ranking and improve the information decay horizon while maintaining the liquidity-conviction benefits.

## Insights used
- [strategy_mutation][harmful][high]
- [threshold_tuning][beneficial][high]
- [new_mechanism][beneficial][medium]

## Concrete changes from the parent
1. **Replaced instantaneous intraday price-range pressure with a 20-day volume-weighted momentum trend.** — The original intraday signal was too noisy and reactive, leading to excessive turnover; shifting to a 20-day horizon with volume weighting aligns the factor with liquidity conviction, improving sustainability.
2. **Introduced a volume-conviction weight (current volume / 60-day average volume) to scale the momentum signal.** — Weighting price changes by relative abnormal volume ensures that the signal only reacts to high-conviction moves, improving the signal-to-noise ratio compared to raw return-based momentum.

