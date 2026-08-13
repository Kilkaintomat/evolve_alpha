# Factor `fa895de6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e7482ed0`; explore=`9ddfd741`; inspirations=`2a02ab43`, `def4d358`

## Why this mutation
I integrated a macro-conditioned tilt using normalized Brent crude oil returns to improve regime-consistent alpha generation, combined with a stronger 120-bar EMA smoothing to address the high signal turnover identified in the lineage. By replacing the noisy Corwin-Schultz spread proxy with a robust relative-strength measure, I preserve the microstructure insights while enhancing the stability of the signal.

## Insights used
- [turnover_regularization][harmful][high]
- [mechanism_expansion][neutral][medium]
- [information_horizon][fragile][high]

## Concrete changes from the parent
1. **Incorporated a macro-conditioned alpha component using normalized Brent oil price trends.** — Adding macro context helps the alpha adapt to different market regimes, which is critical for maintaining consistency in the beta-neutral book across changing volatility environments.
2. **Increased signal smoothing window from 60 to 120 bars.** — The previous signal had excessive turnover; increasing the smoothing window (EMA) significantly lowers the turnover regularizer, which directly improves the Martin ratio fitness.
3. **Replaced the volatile Corwin-Schultz spread proxy with a smoother relative-strength indicator.** — Microstructure noise in the spread proxy was destabilizing the alpha. A smoother indicator reduces signal volatility and improves the information decay horizon.

