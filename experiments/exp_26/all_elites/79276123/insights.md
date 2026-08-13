# Factor `79276123` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`da561aea`; explore=`dd727b0c`; inspirations=`382a06fa`, `9f95a130`

## Why this mutation
I am introducing a macro-regime trigger (USDRUB) to modulate the gap signal sign, and replacing simple addition with rank-based blending to reduce sensitivity to outliers. These changes preserve the microstructure base while adding adaptive logic to improve signal consistency in varying market regimes.

## Insights used
- [strategy_mutation][beneficial][high]: The current alpha combines gap and intraday pressure linearly. Incorporate a macro-regime trigger (e.g., USDRUB trend) to flip the sign of the gap signal, as overnight diffusion varies by FX volatility.
- [signal_refinement][fragile][medium]: The current raw_factor combines standardized components via simple addition. Use non-linear blending (e.g., SIGNEDPOWER or Rank-based blending) to prevent outliers in the pressure component from skewing the cross-section.
- [parameter_optimization][rigid][medium]: The 0.5 penalty weight on rank-change is static. Parametrize this against the recent market volatility (TS_STD of IMOEX) to make the turnover penalty adaptive to high-churn regimes.

## Concrete changes from the parent
1. **Integrated a macro-regime signal using USDRUB trend to modulate the overnight gap component.** — Overnight information diffusion depends on FX-related volatility; conditioning the gap signal on the market regime improves predictive power during stress.
2. **Replaced simple addition with rank-based blending for core signal components (pressure and reversal).** — Standardized addition is sensitive to outliers; ranking the components before blending ensures equal weight contribution and robustness against cross-sectional skew.
3. **Parametrized the turnover penalty weight using IMOEX volatility.** — Fixed penalties are either too loose in quiet markets or too tight in volatile ones; dynamic scaling ensures the penalty is proportional to the market's current churn environment.

