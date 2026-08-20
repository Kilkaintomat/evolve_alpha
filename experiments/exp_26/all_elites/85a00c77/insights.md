# Factor `85a00c77` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1f604913`; explore=`000d9790`; inspirations=`64f9e0b9`, `7186d260`

## Why this mutation
The prior factor suffered from high turnover due to short-term momentum and sensitivity to noise; I am introducing a longer-term trend signal using DECAYLINEAR to improve persistence and adding a liquidity-weighted volume component to capture institutional conviction. These changes specifically address the high signal turnover and style correlation identified in the lineage insights while maintaining the robust multi-component mechanism.

## Insights used
- Turnover is high (138.4) dragging on fitness. Increase EMA window (10) on momentum or use DECAYLINEAR for slower signals to reduce turnover cost (signal_turnover_ann).
- Current signal relies on price-based metrics. Integrate volume-based metrics like abnormal volume (volume / EMA(volume, 60)) to capture liquidity-driven reversals.
- Style correlation (0.849) is high. The factor is dominated by momentum. Introduce microstructure inputs like Amihud liquidity or Corwin-Schultz spread to lower style_max_corr.

## Concrete changes from the parent
1. **Replaced the EMA(10) momentum with a DECAYLINEAR(30) trend signal to increase signal persistence and reduce turnover cost.** — High turnover (138.4) was significantly penalizing the net PnL; longer-term decay windows promote more stable rankings, which improves the net_pnl by reducing the turnover_reg.
2. **Integrated an abnormal volume multiplier (Volume / EMA(Volume, 60)) and a price-impact liquidity proxy (Amihud-style).** — Diversifying beyond price-only inputs lowers the style_max_corr (currently 0.849) by adding microstructure features that better capture institutional conviction and liquidity-driven reversals.

