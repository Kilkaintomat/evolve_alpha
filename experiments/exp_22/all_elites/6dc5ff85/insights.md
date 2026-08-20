# Factor `6dc5ff85` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f6708fe3`; explore=`8d805f9d`; inspirations=`cd03cd5d`, `62f79f00`

## Why this mutation
I have stabilized the signal by replacing the noisy macro-multiplier with a robust dividend-yield component and extended momentum windows to 126 bars to improve rank autocorrelation. By incorporating a Garman-Klass volatility estimator and reducing the lottery-penalty weight, the factor is now less prone to excessive churn while capturing structural alpha.

## Insights used
- turnover_regularization[harmful][high]
- strategy_mutation[beneficial][medium]
- strategy_mutation[beneficial][high]

## Concrete changes from the parent
1. **Replaced the volatile USDRUB regime-multiplier with a dividend-yield component to provide a structural long-only tailwind; specifically added `RANK(div_yield)`.** — Dividend yield is a persistent structural factor that supports long-only returns and helps offset turnover costs, providing a more stable anchor than transient macro-trend multipliers.
2. **Extended momentum lookback window from 60 to 126 bars to improve signal persistence; specifically updated `EMA(res_ret, 126)`.** — Longer-window momentum reduces sensitivity to short-term market noise, increasing rank autocorrelation and reducing signal turnover, which is critical for lowering the regularizer penalty.
3. **Replaced the Parkinson volatility measure with a more robust Garman-Klass range-based estimator; specifically using `(0.5 * log(h/l)**2 - (2*log(2)-1) * log(c/o)**2)`.** — Garman-Klass is more efficient than Parkinson as it incorporates opening and closing prices, leading to a more reliable volatility scaling signal that stabilizes the overall ranking.

