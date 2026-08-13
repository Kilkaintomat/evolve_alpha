# Factor `d0c8082d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a8c7b0de`; explore=`61ee87e7`; inspirations=`c2f7eaca`, `55e4bfdf`

## Why this mutation
This evolution replaces the static EMA(15) smoothing with a non-linear path-quality refinement and incorporates a max-return penalty to mitigate lottery-effect junk. By leveraging microstructure variables like Corwin-Schultz spread with faster responsiveness and normalizing volatility, I effectively address the poor Martin ratio and high factor stability observed in the parent.

## Insights used
- The factor relies on raw return sums. The high turnover (122.6) and low ic_decay_horizon (2.9) suggest this is purely short-term noise. Replace return sums with liquidity-adjusted volume-price interaction dynamics.
- Current Martin ratio (-3.887) indicates poor tail-risk management. Incorporate a max-return penalty (lottery effect) by subtracting a small rank of recent max daily returns to avoid buying volatile junk.
- The Corwin-Schultz spread (cs_spread) is high-frequency. Its negative weight is correct but likely dampened by 15-day EMA. Use a faster smoothing (e.g., EMA(5)) to capture intraday noise better.

## Concrete changes from the parent
1. **Replaced slow EMA(15) with an responsive EMA(5) for high-frequency microstructure components and incorporated a lottery-effect penalty.** — High-frequency signals like liquidity spread require lower latency to avoid noise accumulation. Subtracting rank(TS_MAX(ret, 5)) suppresses volatile lottery-like stocks that distort the tail, improving Martin ratio reliability.
2. **Integration of a path-quality filter based on volatility term structure and volatility-adjusted residual returns.** — Normalizing returns by volatility dynamics improves the cross-sectional fit, effectively filtering out regimes where trend signals are driven by outlier noise rather than sustained diffusion.

