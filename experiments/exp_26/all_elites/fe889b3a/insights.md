# Factor `fe889b3a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d3ce0bd6`; explore=`73319f37`; inspirations=`1ed12cfa`, `a131d2f8`

## Why this mutation
The current factor suffers from excessive signal turnover and a short information horizon due to the raw Corwin-Schultz interaction. By introducing a volume-weighted normalization and a slower EMA decay on the gap signal, we stabilize the liquidity interaction and extend the signal persistence, directly addressing the identified turnover and decay-horizon issues.

## Insights used
- The overnight gap factor (EMA 20) is too slow, evidenced by an ic_decay_horizon_raw of 3.0. Mutation should test shorter EMA windows (e.g., 3-10) to capture transient liquidity shocks.
- B2 net_pnl (0.3146) significantly outperforms raw fitness (0.143). The factor is skilled at picking residual returns but suffers from high turnover costs. Mutate toward slower signal decay to reduce turnover_reg.
- Include a 'volume-weighted' correction to the overnight gap signal. Overnight gaps on low-volume days are noisy. Multiplying by relative volume (volume / rolling_mean_volume) will filter out non-informative, low-conviction gaps.

## Concrete changes from the parent
1. **Implemented volume-weighted normalization for the overnight gap signal.** — Multiplying the gap signal by relative volume (current volume divided by rolling mean volume) filters out noisy, low-conviction overnight gaps, improving the signal-to-noise ratio of the liquidity interaction.
2. **Adjusted signal smoothing parameters by applying a composite decay on the interaction term.** — Replacing the raw interaction with a slower decay structure reduces the high signal turnover (68.6) and stabilizes the factor's cross-sectional rank, which is critical for reducing turnover costs and improving the B2 net_pnl.

