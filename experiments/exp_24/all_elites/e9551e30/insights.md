# Factor `e9551e30` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`71c8d924`; explore=`3dfb2767`; inspirations=`b5d31997`, `2286e69f`

## Why this mutation
I am transitioning the signal toward a more stable additive structure and incorporating a volatility-adjusted microstructure filter to enhance beta-neutral performance. By leveraging the insights from the high-fitness parent while applying the requested refinements to the beta-neutral book B2, I expect to improve the consistency of idiosyncratic alpha capture.

## Insights used
- [strategy_mutation][beneficial][high]: The signal combines pressure, momentum, and gaps but has high turnover (91.5) and weak beta-neutral performance. The multiplicative interaction of RANK factors is too aggressive; consider additive combinations to stabilize rankings.
- [policy_bias_optimization][harmful][high]: The beta-neutral book (B2) performs poorly (Sharpe -0.223). The beta-neutral residual return calculation (REGBETA) should be replaced with a more stable, longer-window estimate (e.g., 126 or 252 days) to avoid beta-noise.
- [strategy_mutation][beneficial][medium]: The overnight gap signal (o / prev_c) is noisy. Replace or augment it with a volatility-adjusted measure, such as the Parkinson range vol, to filter out gaps caused by low-liquidity overnight noise.

## Concrete changes from the parent
1. **Standardized the additive combination of components using ZSCORE normalization.** — Replacing multiplicative interactions with additive ZSCORE-weighted components prevents extreme outliers from dominating the RankIC, leading to more robust cross-sectional ordering and reduced turnover.
2. **Increased the beta estimation window from 60 to 252 days for the residual alpha calculation.** — Longer-window beta estimation provides a more stable estimate of market sensitivity, reducing the 'beta-noise' that was negatively impacting the B2 book performance in the parent version.
3. **Integrated a Parkinson-volatility dampener for the overnight gap component.** — Filtering the gap signal with Parkinson volatility (high/low range) helps suppress signals during high-noise, low-liquidity overnight periods, which improves the signal-to-noise ratio.

