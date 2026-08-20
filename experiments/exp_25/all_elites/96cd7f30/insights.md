# Factor `96cd7f30` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`875aa3a7`; explore=`e2d4d08a`; inspirations=`a701c9bd`, `a18713e0`

## Why this mutation
I am combining the microstructure signal from the parent with a new macro-regime interaction and a more stable smoothing mechanism. By integrating USDRUB-correlation as a multiplier for the price-VWAP pressure and replacing the short-window EMA with a longer-term DECAYLINEAR, I aim to lower turnover while capturing meaningful alpha regimes.

## Insights used
- strategy_mutation: High factor_autocorr_raw (0.993) and signal_turnover_ann (21.3) indicate the signal is too slow. Mutation should increase sensitivity to recent price action to reduce autocorrelation.
- strategy_mutation: Macro-conditioning with USDRUB correlation is a novel mechanism but currently additive. Consider multiplicative interaction with res_ret to isolate alpha regimes.
- strategy_mutation: Introduce overnight drift (log(open/close_prev)) as an additional alpha component. It is distinct from the current daily price-liquidity mechanism and well-suited for the MOEX environment.

## Concrete changes from the parent
1. **Introduced multiplicative macro-regime interaction by multiplying price-VWAP divergence with the 60-day correlation between returns and USDRUB.** — This maps the microstructure signal to macro-regime sensitivity, ensuring the factor tilts towards stocks that react consistently to currency shocks, improving robustness.
2. **Added an overnight gap component (log(open/close_prev)) and integrated it with the intraday pressure signal using additive blending.** — Overnight gaps provide a distinct information source in MOEX; adding them diversifies the alpha mechanism beyond pure intraday reversion.
3. **Replaced the 10-bar EMA with a 30-bar DECAYLINEAR smoothing window.** — The 30-bar decay provides a better balance between signal persistence (reducing high-frequency turnover) and responsiveness compared to the overly aggressive 10-bar EMA.

