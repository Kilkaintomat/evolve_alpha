# Factor `88b6e37f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c3c2984d`; explore=`f8ea28df`; inspirations=`6788978b`, `d75ecbe2`

## Why this mutation
This model addresses high turnover and low IC by replacing a noisy high-recency signal with a smoother, microstructure-based volatility range indicator conditioned on macro-context. By integrating Parkinson range volatility and USDRUB trend filtering, we aim to capture regime-dependent alpha while significantly reducing signal churn compared to the original IMAX-10 mechanism.

## Insights used
- mechanism_redundancy
- turnover_optimization
- mechanism_expansion
- signal_decorrelation

## Concrete changes from the parent
1. **Replaced short-term price high recency with a Parkinson volatility measure (High-Low range scaled by Close) to capture intraday microstructure information.** — Parkinson volatility is a more robust indicator of intraday range than peak recency, capturing broader liquidity dynamics and reducing noise-driven ranking updates.
2. **Introduced USDRUB-trend conditioning and DECAYLINEAR smoothing to the signal generation flow.** — Conditioning on macro-regimes decorrelates the factor from standard market-neutral momentum, while linear decay smoothing drastically reduces signal churn and turnover-related regularizer costs.

