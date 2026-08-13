# Factor `754d448c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1e4226eb`; explore=`1be09ecd`; inspirations=`6788978b`, `dba62dca`

## Why this mutation
I am addressing the high turnover and instability of the current factor by increasing signal smoothing windows, replacing noisy binary signal signing with continuous scaling, and introducing beta-neutralization to improve the core fitness metrics. These changes balance the need for short-term liquidity signals with the requirement for long-term stability in a long-only book.

## Insights used
- The signal turnover (76.5) is extremely high, causing a 0.191 regularizer penalty. The 20-day smoothing (DECAYLINEAR) is insufficient to stabilize the rank. Mutation should increase decay to 60+ days.
- The beta-neutral book (b2_net_pnl 0.7181) outperforms the selection series. The factor requires stronger beta-neutralization by explicitly subtracting REGBETA(ret, mkt_ret, 252) from the raw returns before ranking begins.
- The ret-vol correlation (TS_CORR) used for signing the pressure is noisy. Replacing the binary np.sign(corr) with a continuous ZSCORE or scaling by magnitude would likely improve RankIC stability (currently 0.0056).

## Concrete changes from the parent
1. **Increased signal smoothing from a 20-day DECAYLINEAR to a 60-day EMA to reduce signal turnover and regularizer penalties.** — High turnover (76.5) was heavily penalizing the fitness score. By increasing the persistence window to 60 days, we reduce the turnover regularizer and stabilize the rank autocorrelation closer to the archive preference of 0.9.
2. **Replaced the binary np.sign(correlation) with a continuous ZSCORE(correlation) function for signing the intraday pressure.** — Binary sign-flipping creates sharp, noisy transitions in the alpha signal. Using a continuous ZSCORE allows for gradual shifts in market regime detection, improving RankIC stability and reducing extreme signal volatility.
3. **Explicitly beta-neutralized the return input using a 252-day REGBETA before signal construction.** — Since the beta-neutral book B2 outperformed the regular book, explicitly incorporating beta-neutralization into the factor mechanism forces the ranking to focus on stock-specific alpha rather than market rides, leading to more resilient long-only performance.

