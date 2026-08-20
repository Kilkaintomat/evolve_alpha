# Factor `d08b6c90` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4e729116`; explore=`56272745`; inspirations=`41b434bf`, `3bd98312`

## Why this mutation
The model adopts a more stable, longer-horizon momentum approach (126d) while replacing high-frequency overnight signals with a robust liquidity-shock measure (Amihud divergence). By replacing the rigid binary macro-tilt with a continuous ZSCORE-based signal, we expect smoother transitions and lower turnover regularizer impact.

## Insights used
- High signal turnover (111.9) significantly reduces fitness. Replace high-frequency components like 'overnight_drift' (20d EMA) with longer-horizon signals (60d-126d) to reduce rank autocorrelation and turnover costs.
- The macro_bias (USDRUB) logic is binary (-1/1). Use a smoother transition (e.g., ZSCORE or logistic function) to reduce sharp ranking shifts that contribute to high turnover.
- Amihud_shock adds noise. Replace with Corwin-Schultz spread estimation (high/low price ratio) to better capture liquidity-driven alpha without the instability of log-transformed Amihud.

## Concrete changes from the parent
1. **Transition from high-frequency overnight drift to a 126d-horizon residual momentum signal.** — High-frequency signals often suffer from churn in the MOEX environment; increasing the window stabilizes the rank-cross-section, reducing the turnover penalty.
2. **Replace binary macro-bias with a continuous ZSCORE of USDRUB log-returns.** — Binary filters create discontinuous jumps in factor values at each bar; continuous scaling allows for more gradual and reliable regime-based signal modulation.
3. **Introduce a Corwin-Schultz spread proxy to replace the volatile Amihud shock.** — Corwin-Schultz prices in latent microstructure liquidity more stably than Amihud, which is frequently distorted by low trading volume days.

