# Factor `f442cd88` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`73319f37`; explore=`edb3723a`; inspirations=`08b9a653`, `0675fa0f`

## Why this mutation
The prior iteration failed due to excessive turnover from a 5-day window and loose clipping. I am re-introducing a more stable 20-day EMA for the gap, incorporating a volume-based conviction filter to dampen noise, and using RANK instead of ZSCORE to ensure better cross-sectional robustness against extreme outliers.

## Insights used
- The overnight gap factor (EMA 20) is too slow, evidenced by an ic_decay_horizon_raw of 3.0. Mutation should test shorter EMA windows (e.g., 3-10) to capture transient liquidity shocks.
- B2 net_pnl (0.3146) significantly outperforms raw fitness (0.143). The factor is skilled at picking residual returns but suffers from high turnover costs. Mutate toward slower signal decay to reduce turnover_reg.
- Include a 'volume-weighted' correction to the overnight gap signal. Overnight gaps on low-volume days are noisy. Multiplying by relative volume (volume / rolling_mean_volume) will filter out non-informative, low-conviction gaps.

## Concrete changes from the parent
1. **Integrated an abnormal volume filter by dividing current volume by a 60-bar rolling mean, ensuring signal strength is proportional to liquidity conviction.** — This filters out low-conviction overnight gaps that occur on low-volume days, reducing noise-driven turnover as suggested by the lineage insights.
2. **Switched from ZSCORE to RANK to provide a bounded, uniform cross-sectional representation.** — ZSCORE is prone to outlier sensitivity in microstructure signals; RANK ensures that extreme daily price movements do not disproportionately bias the portfolio weightings.
3. **Adjusted EMA window sizes to a balanced 10-period parameter.** — The 5-period window proved too volatile (high turnover), and the 20-period was identified as too slow; 10 represents a compromise to capture transient shocks while maintaining signal persistence.

