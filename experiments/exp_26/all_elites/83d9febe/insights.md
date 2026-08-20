# Factor `83d9febe` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8fe34191`; explore=`0d532f54`; inspirations=`cc92a648`, `08f51179`

## Why this mutation
I am introducing a multi-factor signal that combines trend quality with volume confirmation, explicitly addressing the high factor_autocorr_raw and low ic_tstat issues by using a shorter window for the trend component and integrating volume-price correlation. By incorporating cross-sectional ZSCORE normalization and beta-residualization, I aim to stabilize the ranking and improve the beta-neutral book performance, directly addressing the poor martin_recency of the parents.

## Insights used
- High factor_autocorr_raw (0.964) and signal_turnover_ann (50.5) suggest the trend-quality signal is too sticky; reduce window size or combine with a faster-moving component to improve responsiveness.
- Add volume-price interaction (e.g., CORR(volume, ret)) to the current price-only trend signal; current reliance on simple close-price R-squared is style-limited.
- The signal is too similar to pure momentum (style_max_corr=0.212). Subtract the beta-adjusted component using REGBETA(c, mkt_ret, 30) to improve beta-neutral book (b2) performance.

## Concrete changes from the parent
1. **Integrated a volume-price interaction term by calculating the rolling correlation between returns and traded volume; specifically using CORR(ret, volume, window=22).** — This change captures liquidity-confirmed price movements, preventing the signal from being purely style-dependent on price and improving the diversity of the alpha mechanism.
2. **Implemented a beta-residualized trend component by subtracting the beta-adjusted market return from the security return; utilizing REGBETA(ret, mkt_ret, 30).** — This directly improves the beta-neutral book performance (b2 metrics) by stripping out market-linked price trends that do not contribute to idiosyncratic alpha.
3. **Normalized the final ranking using cross-sectional ZSCORE and reduced the trend window from 30 to 22.** — These changes improve responsiveness to recent market conditions, reducing autocorrelation and addressing decay patterns in the signal-turnover trade-off.

