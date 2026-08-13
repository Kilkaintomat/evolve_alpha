# Factor `70c33364` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b37f8fc3`; explore=`04eb3115`; inspirations=`25844ca2`, `c021bc42`

## Why this mutation
Acting on insights regarding signal turnover (signal_turnover_ann) and noisy macro coupling (hard sign() of USDRUB), I have replaced the binary regime flip with a smooth tanh-based multiplier and introduced a Corwin-Schultz liquidity component to improve microstructure alpha. The strategy blends the proven trend-following mechanism with a more robust, liquidity-sensitive framework to lower turnover while increasing the information content (RankIC).

## Insights used
- [strategy_mutation][harmful][high]: The macro_regime multiplier uses a hard sign() function on USDRUB trends, causing binary, unstable signal flips. Replace with a smooth sigmoid or tanh transform to dampen regime-switching noise.
- [turnover_reduction][beneficial][high]: The signal_turnover_ann (79.4) is inefficient given the RankIC (0.0126). Increase EMA smoothing windows (e.g., from 60 to 120+) on gap_signal and raw_signal to improve factor_autocorr_raw.
- [mechanism_expansion][beneficial][medium]: The current gap_signal uses open/close price. Introduce microstructure-based liquidity signals like the Corwin-Schultz spread (high/low price ratios) to better capture intraday volatility and liquidity risk premiums.

## Concrete changes from the parent
1. **Replaced the binary hard-sign macro multiplier with a smooth tanh-based regime adaptation.** — Binary signal flips create excessive turnover and regime-dependent instability. Using hyperbolic tangent creates a smooth transition across macro states, dampening regime-switch noise.
2. **Integrated Corwin-Schultz spread as a liquidity-risk penalty component.** — Adding a microstructure cost factor captures information about adverse selection or liquidity friction, which is often mispriced in raw momentum, helping to decohere the signal from pure style momentum.
3. **Doubled EMA smoothing window lengths for all core components (60 -> 120 days).** — Reducing signal frequency is necessary to improve the RankIC-to-turnover ratio. Longer windows filter transient noise, increasing the fidelity of the persistent alpha components.

