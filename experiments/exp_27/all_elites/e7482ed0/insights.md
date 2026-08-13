# Factor `e7482ed0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2f18fde5`; explore=`ad78ddf9`; inspirations=`d5fe04cf`, `1663a350`

## Why this mutation
This model addresses high turnover and drawdown issues by replacing aggressive short-term reversal with a robust path-quality volatility trade-off metric, and enforcing turnover control via a more aggressive 60-bar EMA filter. By gating the signal with a structural liquidity filter and shifting to a multiplicative interaction, the mechanism reduces style crowding while stabilizing the cross-sectional ranking.

## Insights used
- The signal decay (DECAYLINEAR, 15) is too slow, causing a high signal_turnover_ann (43.8) which reduces fitness via the 0.110 turnover_reg. Shorten the decay window to increase turnover efficiency.
- Introduce a Parkinson Range (high/low volatility) component. The current mechanism ignores price range, which is critical for identifying liquid and tradable regimes in MOEX equities.
- Replace DECAYLINEAR(20) with a more aggressive smoothing filter (e.g., EMA(span=60)) to force the model to hold positions longer.

## Concrete changes from the parent
1. **Replaced short-term return reversal with a Path Quality metric (TS_STD/TS_MEAN ratio) and introduced a Parkinson Range volatility scaling factor.** — Moving from high-frequency reversal to volatility-adjusted trend strength improves signal durability and mitigates the style-saturation common in 5-day return rank factors.
2. **Replaced DECAYLINEAR smoothing with a longer-window 60-bar EMA and implemented a volume-based regime filter.** — Aggressive smoothing forces lower turnover and longer holding periods, directly addressing the excessive turnover penalty that degraded the Martin ratio.

