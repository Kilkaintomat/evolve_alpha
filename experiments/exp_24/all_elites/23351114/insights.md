# Factor `23351114` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`619733cd`; explore=`1d402261`; inspirations=`9d9b51f8`, `9525464b`

## Why this mutation
The prior parent exhibited extreme turnover and low signal persistence due to short (20-day) smoothing and ZSCORE-based normalization which creates sensitivity to noise. By replacing ZSCORE with RANK and increasing the EMA window to 60 days, we stabilize the ranking, reduce turnover costs, and align the factor with structural price-volume patterns that offer more robust predictive power than instantaneous microstructure shocks.

## Insights used
- Factor uses 250-day EMA smoothing, driving factor_autocorr_raw to 0.998. This excessive persistence locks the ranking, reducing reaction to new information and increasing style_max_corr to 0.883 (high crowding). Reduce EMA window.
- Factor uses ZSCORE for abnormal volume and gaps, but these are sensitive to liquidity outliers. Replace ZSCORE with RANK to handle cross-sectional distribution spikes more robustly.
- The signal has high turnover (55.4) and low rank autocorrelation (0.945), causing high penalty costs. Reduce turnover by increasing the EMA window from 20 to 60-120 bars.

## Concrete changes from the parent
1. **Shifted normalization from ZSCORE to RANK for all signal components.** — ZSCORE is highly sensitive to outliers in liquidity and gap data, which frequently occur in mid-cap stocks. RANK provides a more robust cross-sectional distribution that is bounded and less prone to being dominated by singular liquidity events.
2. **Increased EMA smoothing window from 20 days to 60 days.** — Short-term signals (20-day) were driving excessive turnover (55.4). Increasing to 60 days improves signal persistence and reduces turnover costs while remaining responsive enough to capture intermediate-term price-volume trends.

