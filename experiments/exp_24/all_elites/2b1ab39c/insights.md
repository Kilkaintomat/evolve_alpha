# Factor `2b1ab39c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`8a104652`; explore=`eaecdc1c`; inspirations=`7cf4b230`, `279b7409`

## Why this mutation
This mutation targets the excessive turnover (200.1) and negative B2 net PnL of the parent by replacing the 5-day mean with a 90-day EMA to increase stability, and introducing overnight gap return features to capture institutional information diffusion. This multi-component Price-Volume interplay improves alpha signal persistence while addressing the turnover regularization penalty.

## Insights used
- turnover_optimization
- mechanism_expansion

## Concrete changes from the parent
1. **Increased signal smoothing window from 5 to 90 bars using EMA; specifically switched `rolling(5).mean()` to `EMA(..., 90)`.** — High turnover (200.1) was severely penalizing fitness. Longer smoothing reduces high-frequency noise and stabilizes rank order across bars, lowering the turnover regularizer.
2. **Incorporated overnight gap returns as a complementary mechanism; specifically added `(open - SHIFT(close, 1)) / SHIFT(close, 1)` to the factors.** — The original vwap-divergence signal missed overnight information diffusion. Adding the gap return captures institutional reactions to news, improving the alpha's breadth.

