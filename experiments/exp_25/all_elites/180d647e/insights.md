# Factor `180d647e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`573354cd`; explore=`f6f86f7b`; inspirations=`1b347e06`, `cffca043`

## Why this mutation
I combined the successful price-VWAP divergence mechanism from the high-performing parent with a new macro-conditioned sensitivity to USDRUB and a volume-weighted opening gap filter. This approach preserves proven mean-reversion alpha while introducing regime-awareness, expected to improve RankIC and robustness against market-wide shocks.

## Insights used
- [strategy_mutation][beneficial][high]: Current signal turnover is 60.9, significantly higher than optimal levels (<10-20). The DECAYLINEAR(35) window is too short; increase decay windows to 60-120 bars to lower turnover and stabilize the rank.
- [mechanism_exploration][beneficial][high]: Add a macro-conditioned tilt by multiplying the raw_alpha by the trailing 60-day correlation of the stock with USDRUB, capturing regime-specific sensitivities to FX volatility.
- [mechanism_exploration][beneficial][medium]: The gap_normalized component uses high/low range, but ignores overnight liquidity. Incorporate volume-to-adv ratio during the opening auction to weight the gap signal, filtering low-conviction noise.

## Concrete changes from the parent
1. **Extended DECAYLINEAR windows from 35 to 90 bars to improve signal stability and reduce turnover regularizer.** — High turnover (60.9) was penalizing fitness; lengthening the decay window dampens high-frequency noise and aligns the signal with the empirical decay horizon, improving RankICIR.
2. **Incorporated macro-conditioned tilts by scaling the alpha with the 60-day correlation vector between individual stock returns and USDRUB changes.** — Adding macro-sensitivity helps the factor adapt to regime shifts (FX volatility impacts), addressing the lack of regime-awareness in the baseline model.
3. **Added a volume-weighted opening gap filter using the ratio of opening volume to 60-day median turnover.** — Filtering overnight gaps by opening liquidity excludes low-conviction price movements, strengthening the signal-to-noise ratio in opening auction returns.

