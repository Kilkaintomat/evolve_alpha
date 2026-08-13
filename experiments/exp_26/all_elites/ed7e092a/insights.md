# Factor `ed7e092a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1f604913`; explore=`000d9790`; inspirations=`64f9e0b9`, `fb42616f`

## Why this mutation
The factor's high turnover is addressed by replacing standard EMA with DECAYLINEAR smoothing for better persistence, and the style correlation is lowered by integrating a microstructure-based Amihud liquidity measure. These targeted changes align with the strategy of improving signal robustness without sacrificing the successful momentum-based core mechanism.

## Insights used
- Turnover is high (138.4) dragging on fitness. Increase EMA window (10) on momentum or use DECAYLINEAR for slower signals to reduce turnover cost (signal_turnover_ann).
- Style correlation (0.849) is high. The factor is dominated by momentum. Introduce microstructure inputs like Amihud liquidity or Corwin-Schultz spread to lower style_max_corr.
- Current signal relies on price-based metrics. Integrate volume-based metrics like abnormal volume (volume / EMA(volume, 60)) to capture liquidity-driven reversals.

## Concrete changes from the parent
1. **Replaced simple exponential smoothing with DECAYLINEAR smoothing to enhance signal persistence.** — DECAYLINEAR assigns more weight to recent data while maintaining a longer memory tail than standard EMA, which effectively reduces churn and turnover-related costs.
2. **Integrated an Amihud-style liquidity impact measure as a new signal component.** — By incorporating a liquidity-based anomaly into the multi-factor ensemble, we diversify the signal away from pure momentum, directly addressing the high style correlation.

