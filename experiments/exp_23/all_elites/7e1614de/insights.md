# Factor `7e1614de` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7e87178e`; explore=`58ed755b`; inspirations=`7db9a610`, `88f744ca`

## Why this mutation
Used a hybrid approach to leverage the microstructure-depth of the current mechanism while curbing the excessive signal turnover found in recent iterations. By replacing standard volatility with a volume-weighted Parkinson range and introducing turnover-based quality filtering, we expect to stabilize the signal's information horizon without sacrificing responsiveness.

## Insights used
- High signal turnover (277.6) significantly penalizes fitness (turnover_reg=0.694). The factor is too sensitive to daily noise; increase DECAYLINEAR windows for momentum (40) and volatility proxy (20) to smooth rankings.
- Use 'turnover' (daily share turnover ratio) as a filter to exclude illiquid names that exacerbate slippage and turnover costs.
- Introduce volume-weighting (using 'value' or 'turnover') to prioritize high-conviction trades.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing windows for both the momentum component and the volatility proxy; specifically increased momentum decay from 40 to 60 days.** — High signal turnover was the primary factor dragging down fitness in the parent candidates. Extending the decay reduces high-frequency response to noise, effectively lowering turnover costs.
2. **Introduced a turnover-based liquidity filter by scaling the raw signal by the rank of daily share turnover.** — Illiquid names introduce execution slippage that punishes book performance. Excluding or dampening these names in high-frequency regimes stabilizes the net PnL and reduces the turnover penalty.
3. **Replaced simple return-based scaling with a volume-weighted Parkinson range volatility proxy.** — Volume-weighting the Parkinson range ensures that volatility estimates are more representative of market participant conviction rather than low-volume price gaps, improving the signal-to-noise ratio.

