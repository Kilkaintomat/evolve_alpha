# Factor `d0adbe5d` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`64c94fd4`; explore=`b3a86318`; inspirations=`88a25a35`, `9cbed0db`

## Why this mutation
I am combining the structural robustness of the Parkinson-volatility normalized low-price reversal with a beta-neutralization and volume-price interaction mechanism to address both signal churn and the lack of idiosyncratic alpha capture. By incorporating overnight gap signals and using adj_close, the factor becomes more resilient to corporate actions and microstructure noise while explicitly targeting idiosyncratic price-level reversals.

## Insights used
- High turnover (1760.3) destroys fitness via the 0.0025 penalty. The 6-bar mean ratio is too noisy. Switch to a lower-frequency mechanism or smooth the signal with a longer decay.
- The current factor uses raw 'close'. Utilize 'adj_close' to properly account for corporate actions, preventing artificial signals during dividend payouts or splits.
- Incorporate volume-price interplay by using the ratio of 'value' to 'volume' (VWAP) against 'close' to capture liquidity-based pressure.
- The factor ignores beta-residualization. Explicitly subtract beta * mkt_ret to focus on idiosyncratic stock alpha, improving the RankIC (currently 0.0425).

## Concrete changes from the parent
1. **Integrated beta-residualization by subtracting trailing 250-bar beta-weighted market returns from individual stock returns.** — Beta-residualization removes market-wide beta exposure, forcing the signal to rank stocks based solely on idiosyncratic performance, which directly addresses the low RankIC in the baseline.
2. **Replaced raw close-based reversal with a VWAP-adjusted price ratio against adj_close, normalized by a 60-bar Parkinson volatility estimate.** — Using VWAP vs. adj_close captures liquidity-driven price pressure, while Parkinson volatility normalization scales the signal to account for regime-specific price volatility, reducing erratic ranking churn.

