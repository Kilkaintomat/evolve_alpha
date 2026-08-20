# Factor `d7490676` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d6dca84c`; explore=`2ab1da82`; inspirations=`8fefb0b8`, `0cdffd80`

## Why this mutation
This model integrates a macro-conditioned FX trend factor with a liquidity-adjusted momentum signal, addressing the excessive turnover and style correlation of previous iterations. By normalizing volume and returns using Z-scores and incorporating a decay-smoothed FX trend, the new mechanism captures regime-dependent alpha while maintaining signal persistence.

## Insights used
- [strategy_mutation][beneficial][high]: The factor relies on simple momentum, which suffers from high style correlation (0.887). Introduce a macro-conditioned tilt, such as interacting momentum with Brent or USDRUB returns to capture regime-specific alpha.
- [strategy_mutation][beneficial][medium]: The Amihud-based liquidity adjustment is a strong component. Try replacing the linear ratio with a cross-sectional ZSCORE to normalize the impact of outlier illiquid stocks on the momentum signal.
- [strategy_mutation][fragile][high]: The negative martin_recency (-2.257) suggests poor tail-risk management. Incorporate a volatility-scaling mechanism (e.g., dividing by TS_STD of returns) to dampen signals during high-volatility periods.

## Concrete changes from the parent
1. **Macro-conditioned regime filter: Multiplied the liquidity-adjusted momentum signal by the 20-day trend of USDRUB.** — Interacting the momentum signal with a macro series (USDRUB) introduces regime-specificity, helping the factor adapt to currency shocks that often impact liquidity and market performance on the MOEX.
2. **Cross-sectional Z-score normalization for liquidity and momentum components: Replaced raw ratios with ZSCORE(x).** — Z-score normalization ensures that outlier illiquid or high-momentum stocks do not dominate the cross-sectional ranking, leading to more robust and less volatile factor distributions.
3. **Volatility-dampening mechanism: Added a divisor based on the 20-day trailing standard deviation of returns.** — Scaling by volatility serves as a risk-management layer, dampening signal strength during high-volatility market regimes and improving the stability of the long-only book.

