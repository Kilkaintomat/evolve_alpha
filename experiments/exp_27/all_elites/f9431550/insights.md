# Factor `f9431550` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ceba7531`; explore=`d7eaa9a6`; inspirations=`3a859474`, `15127cf0`

## Why this mutation
This mutation preserves the efficient price-VWAP divergence mechanism from the parent while introducing macro-conditioning via USDRUB trend and a volatility-adjusted scaling factor. By incorporating these non-linear filters, we expect to reduce market-noise sensitivity and enhance the directional persistence of the factor beyond the original 1.0-bar decay horizon.

## Insights used
- mechanism_expansion
- risk_management
- turnover_optimization

## Concrete changes from the parent
1. **Integrated USDRUB trend as a macro-conditioning signal for the divergence measure.** — Anchoring mean-reversion signals to macro-regimes (the FX trend) helps distinguish between idiosyncratic microstructure noise and fundamental price pressure, improving factor robustness.
2. **Implemented volatility-adjustment using a rolling standard deviation of daily returns.** — Normalizing the signal by recent price dispersion reduces the dominance of high-volatility, low-alpha regimes, mitigating the impact of market noise on the beta-neutral book.
3. **Increased EMA smoothing window from 10 to 40 bars.** — Lengthening the smoothing window significantly reduces excessive signal turnover, lowering the regularizer penalty and stabilizing the cross-sectional rank autocorrelation.

