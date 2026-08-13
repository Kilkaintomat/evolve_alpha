# Factor `0b4d1f2d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`58ed755b`; explore=`21ad211f`; inspirations=`7db9a610`, `88f744ca`

## Why this mutation
The parent factor exhibited excessive turnover and inconsistent Martingale-style performance. By incorporating a volume-weighted liquidity filter (Amihud) and lengthening the decay window for signal persistence, we reduce the noise-induced churn while maintaining structural alpha capture.

## Insights used
- High signal turnover (277.6) significantly penalizes fitness (turnover_reg=0.694). The factor is too sensitive to daily noise; increase DECAYLINEAR windows for momentum (40) and volatility proxy (20) to smooth rankings.
- The Martin ratio is poor (-4.674), indicating inconsistent performance across sub-periods. Incorporate a regime-switching mechanism using USDRUB or RUONIA volatility to filter signals when market stability is low.
- Use 'turnover' (daily share turnover ratio) as a filter to exclude illiquid names that exacerbate slippage and turnover costs.

## Concrete changes from the parent
1. **Integrated an Amihud liquidity filter to exclude illiquid names and prevent excessive trading in low-turnover regimes.** — Illiquid assets often exhibit spurious price movements that inflate turnover costs; filtering by turnover ratio stabilizes the rank series and improves net PnL.
2. **Increased the smoothing decay window for momentum and volatility components from 20/40 days to 60 days.** — Longer decay windows dampen the impact of daily microstructure noise, reducing turnover regularizer penalties without sacrificing long-term information decay.
3. **Conditioned the signal output by the rolling volatility of an exogenous macro factor (USDRUB).** — Macro-volatility scaling helps filter out signals during market stress regimes, which has historically improved sub-period consistency (Martin ratio).

