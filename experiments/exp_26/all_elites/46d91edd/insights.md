# Factor `46d91edd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`892fab0c`; explore=`31e8b761`; inspirations=`bbad8201`, `118a7db1`

## Why this mutation
The refined factor integrates microstructure-based liquidity signals (Amihud) to lower style correlation and uses a lower-churn DECAYLINEAR operator to improve signal persistence and reduce turnover. Incorporating a regime-switching gate based on USDRUB trends addresses the observed Martin_recency issues by scaling participation during macro volatility.

## Insights used
- The current factor uses 60-day price trends which are highly correlated with momentum anchors (style_max_corr=0.716). Introduce a microstructure-based component like bid-ask spread proxies or overnight-intraday gap returns to lower style correlation.
- Signal turnover (28.9) is higher than desired for slow rankings (<10). The 60-day TS_MEAN window approach induces high churn. Consider using a longer decay (e.g., DECAYLINEAR) or lower frequency updates.
- The martin_recency (-3.85) is poor, indicating inconsistent returns across time blocks. Introduce regime-switching logic using USDRUB or Brent trends to conditionally scale factor participation during volatility spikes.

## Concrete changes from the parent
1. **Integrated an Amihud liquidity-ratio component to capture cross-sectional liquidity risk as a primary alpha driver.** — Moving away from pure price momentum towards liquidity-based anomalies (like Amihud) reduces style correlation with existing momentum factors, which is critical for long-term library health.
2. **Replaced TS_MEAN window averaging with a DECAYLINEAR smoother to reduce signal churn.** — DECAYLINEAR assigns more weight to recent information while maintaining a long memory, effectively reducing high-frequency noise that produces unnecessary turnover without sacrificing signal intelligence.
3. **Added a regime-adaptive scaling factor based on the 20-day trend of USDRUB.** — This acts as a systematic gate. By reducing exposure during regimes where USDRUB exhibits high volatility or adverse trends, the factor improves consistency across different macro regimes, aiming to correct poor Martin_recency.

