# Factor `27555ef3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3dfb2767`; explore=`71c8d924`; inspirations=`b5d31997`, `2286e69f`

## Why this mutation
The signal currently suffers from excessive turnover and noise, limiting its beta-neutral performance. By replacing VWAP-drift with a more idiosyncratic microstructure measure (Amihud liquidity) and adopting a longer-term decay process, this mutation aims to stabilize rankings and improve the signal-to-noise ratio.

## Insights used
- The signal has high turnover (221.5) and low autocorrelation (0.22). The current mechanism relies on fast momentum. Transition to a slower, decay-based signal to reduce transaction costs and improve risk-adjusted fitness.
- Introduce a cross-sectional lead-lag mechanism using the correlation between individual stock returns and lagging market moves (CORR(ret, mkt.shift(1), 60)). This exploits information diffusion delays which are not currently captured.
- Beta neutralization uses a long 250-bar window (REGBETA(250)). Shorter, regime-sensitive windows (e.g., 60-120 days) for beta estimation would allow the factor to better adapt to rapidly changing market correlations.

## Concrete changes from the parent
1. **Replaced short-term price-volume momentum with a hybrid idiosyncratic alpha combining lead-lag market correlation and Amihud liquidity risk.** — Moving away from simple VWAP drift towards microstructure-grounded factors (lead-lag and liquidity) helps differentiate the alpha from crowded momentum styles and improves robustness to microstructure noise.
2. **Shortened the beta-neutralization REGBETA window from 250 to 120 bars.** — A 120-day window allows for faster regime adaptation to changing market correlations, directly addressing the poor performance of the beta-neutral book B2.
3. **Increased signal smoothing by adjusting DECAYLINEAR from 126 to 200 bars.** — The previous turnover of 221.5 was excessively costly. A longer decay window enforces a slower, more persistent ranking, reducing transaction costs and improving the net PnL of the long-only book.

