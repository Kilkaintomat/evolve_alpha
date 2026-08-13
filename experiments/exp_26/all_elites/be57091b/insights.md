# Factor `be57091b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`eb40344a`; explore=`0550a97c`; inspirations=`fb3bc6c4`, `da075b88`

## Why this mutation
The signal currently suffers from high turnover and inconsistent returns, as indicated by the martin_recency (-3.623) and high turnover costs. By replacing the static volatility dampener with a cross-sectional lead-lag microstructure friction metric and switching to ruble-value turnover for liquidity weighting, the mechanism becomes more robust and responsive to market participation dynamics.

## Insights used
- turnover_control
- strategy_mutation
- liquidity_bias

## Concrete changes from the parent
1. **Introduced a cross-sectional lead-lag microstructure friction factor.** — This replaces the pure momentum component with an interaction between lagged market returns and individual stock returns, helping to identify liquidity-driven mean reversion patterns that pure momentum misses.
2. **Switched liquidity-weighting from raw volume to ruble-value turnover.** — Using ruble turnover (value) provides a more accurate representation of institutional capacity and participation than share-based volume, especially when prices fluctuate significantly.
3. **Replaced static EMA-based dampening with a more responsive volatility-scaling mechanism.** — By using inverse TS_STD of the residual returns, the signal automatically scales down exposure during volatile regimes, which should improve the martin_recency metric by dampening drawdowns.

