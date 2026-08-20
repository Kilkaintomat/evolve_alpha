# Factor `d4dc6937` — how the LLM arrived at it

**Mutation archetype:** Hybrid: Guided Innovation

**Parents:** exploit=`875aa3a7`; explore=`9b5cb58a`; inspirations=`a701c9bd`, `a18713e0`

## Why this mutation
This mutation preserves the successful Corwin-Schultz liquidity friction from the high-fitness lineage while integrating a volatility-normalized overnight gap mechanism to capture information diffusion. By introducing a ZSCORE of turnover and a regime-aware interaction, we enhance the signal's information-to-noise ratio and stabilize the turnover profile, addressing the high-churn issues noted in previous generations.

## Insights used
- High factor_autocorr_raw (0.993) and signal_turnover_ann (21.3) indicate the signal is too slow. Mutation should increase sensitivity to recent price action to reduce autocorrelation.
- Introduce overnight drift (log(open/close_prev)) as an additional alpha component. It is distinct from the current daily price-liquidity mechanism and well-suited for the MOEX environment.
- Liquidity conviction using EMA(turnover, 20) is too volatile. Replace with a ZSCORE of turnover to ensure the conviction weight is relative and stable across the cross-section.

## Concrete changes from the parent
1. **Integration of an overnight information gap mechanism.** — Overnight price changes capture diffusion information distinct from intraday microstructure, improving alpha coverage and reducing reliance on saturated momentum signals.
2. **Replacing raw turnover EMA with a ZSCORE of turnover for conviction weighting.** — ZSCORE normalization ensures the liquidity conviction signal remains robust across different market regimes and avoids the scale-sensitivity of raw volume metrics.
3. **Shortened the decay window for microstructure signals to improve reactivity.** — By reducing the smoothing window from 60 to 30 bars for the microstructure components, we increase signal sensitivity to recent price action, directly addressing high autocorrelation.

