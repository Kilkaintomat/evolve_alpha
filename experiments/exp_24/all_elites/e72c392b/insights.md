# Factor `e72c392b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e8af3053`; explore=`64e7c772`; inspirations=`4a9668af`, `e40cbfe2`

## Why this mutation
I synthesized the robust range-based intraday mechanism of parent 2 with volatility-normalization and temporal smoothing to address the high turnover bottleneck noted in parent 1. This approach replaces the stagnant moving average of value with a liquidity-adjusted, risk-aware microstructure signal that targets intraday mean reversion while controlling for portfolio turnover.

## Insights used
- strategy_mutation
- mechanism_oversimplification
- performance_bottleneck

## Concrete changes from the parent
1. **Implemented a volatility-normalized microstructure signal that captures intraday price-range dynamics; specifically, used (close-low)/(high-low) and normalized by trailing 20-day return volatility.** — This replaces simple volume metrics with a measure of intraday price settling, which is less crowded, and adds volatility-scaling to improve risk-adjusted returns and address the Martin ratio bottleneck.
2. **Replaced short-window raw rank signals with an exponentially weighted moving average (EMA) to smooth the signal.** — High autocorrelation and excessive turnover were penalizing the net fitness; EMA smoothing allows for a more stable ranking that reduces execution costs while maintaining information freshness.

