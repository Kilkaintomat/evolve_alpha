# Factor `c5cc880c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8a90f8b8`; explore=`29294563`; inspirations=`f6b662a2`, `bc28df45`

## Why this mutation
This model blends microstructure-aware execution pressure with a macro-conditioned regime filter. By scaling the price-pressure signal with volatility and modulating it against USDRUB trends, the signal becomes more robust to regime shifts and less correlated with standard momentum, addressing both style-correlation and Martin ratio issues.

## Insights used
- Current momentum-based TS_RANK on close price is style-cloned (style_max_corr 0.927).
- Martin_recency is low (-1.486). Introduce volatility-scaling (e.g., divide by TS_STD) to stabilize the ranking and reduce drawdown-heavy performance spikes.
- Market-residual return is key. Integrate macro-conditioning (USDRUB or Brent trends) to create a regime-aware factor that moves beyond simple price-based momentum.

## Concrete changes from the parent
1. **Introduced a regime-aware microstructure signal by multiplying price pressure against VWAP by the signed trend of USDRUB.** — This targets the market's specific sensitivity to FX, creating a unique cross-sectional tilt that standard momentum factors ignore, reducing style correlation while capturing macro-alpha.
2. **Implemented volatility-scaling using a rolling range (Parkinson-like) and applied EMA smoothing to the signal.** — Volatility-scaling stabilizes the ranking across different market regimes, directly improving Martin_recency, while EMA smoothing reduces rank churn and turnover-related penalties.

