# Factor `e997efbe` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fdca5b97`; explore=`8dbbbebb`; inspirations=`5b023ca6`, `a76e32d1`

## Why this mutation
This model blends microstructure insights (Amihud illiquidity, price-volume correlation) with residual-momentum filtering to reduce style overlap and improve beta-neutral performance. By replacing the high-churn RSI mechanism with a decay-smoothed, liquidity-aware factor, we target higher rank autocorrelation and lower annual turnover.

## Insights used
- turnover_optimization
- mechanism_diversification
- new_mechanism

## Concrete changes from the parent
1. **Integration of liquidity-aware microstructure features (Amihud-style turnover-to-return ratio) to replace redundant price-based RSI momentum.** — Current style correlation is excessive due to price-only RSI usage. By incorporating volume-relative return dynamics, we capture market microstructure friction, which persists better and diverges from simple price-momentum styles.
2. **Introduced a DECAYLINEAR smoothing mechanism on the combined factor to enforce low churn.** — High turnover drives high costs. A linear decay filter provides a slower signal evolution compared to EMA, which helps align the signal's information horizon with a lower churn regime.

