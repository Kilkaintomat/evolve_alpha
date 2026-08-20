# Factor `2a02ab43` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`d7fb19ef`; explore=`d5ae43bd`; inspirations=`d9e84b37`, `39d632d2`

## Why this mutation
The existing strategy failed due to sign-loss from squared terms and excessive turnover. I replaced the squared product with a signed linear combination of liquidity-weighted VWAP pressure and overnight gap dynamics, incorporating a shorter 5-day flow correlation window to capture transient microstructure shifts.

## Insights used
- strategy_mutation: The current signal uses a product of two squared components, resulting in loss of sign information.
- turnover_optimization: The signal_turnover_ann is inefficient (high), reduce the EMA window below 30 or introduce a faster reversal component.
- mechanism_expansion: The VWAP/Range pressure proxy is too simplistic; incorporate turnover-weighted price deviations or overnight gaps.

## Concrete changes from the parent
1. **Replaced squared-product signal construction with a sign-preserving linear combination of microstructure pressure and flow indicators.** — By avoiding SIGNEDPOWER(x, 2), we retain directional information crucial for beta-neutral alpha, preventing the 'dead zone' where momentum and mean-reversion signals cancelled each other out.
2. **Integrated overnight gap returns (Close-Open/Open-PrevClose) and reduced correlation window from 60 to 5 days.** — Shortening the correlation window captures rapid institutional flow persistence, while adding gap-fill logic diversifies the alpha source, addressing the stagnation in RankIC.
3. **Added volatility scaling by dividing the pressure component by the 20-day trailing standard deviation of returns.** — Normalizing by local risk reduces the influence of high-volatility, low-quality noise in the cross-section, which historically caused the high MDD.

