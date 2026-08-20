# Factor `95613b3f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8fe34191`; explore=`37f416dd`; inspirations=`cc92a648`, `915e6589`

## Why this mutation
This solution transitions from a simple 30-day R-squared trend indicator to a multi-factor alpha that incorporates volume-price interaction and beta-residualization to improve signal orthogonality and robustness. By combining RSQUARE_T (trend quality) with abnormal volume (liquidity shocks) and explicitly removing market beta, we address the observed style crowding and beta-correlation issues seen in the parent.

## Insights used
- High factor_autocorr_raw (0.964) and signal_turnover_ann (50.5) suggest the trend-quality signal is too sticky; reduce window size or combine with a faster-moving component to improve responsiveness.
- Add volume-price interaction (e.g., CORR(volume, ret)) to the current price-only trend signal; current reliance on simple close-price R-squared is style-limited.
- The signal is too similar to pure momentum (style_max_corr=0.212). Subtract the beta-adjusted component using REGBETA(c, mkt_ret, 30) to improve beta-neutral book (b2) performance.

## Concrete changes from the parent
1. **Integrated abnormal volume (volume / rolling 60-day mean) into the trend signal to filter for high-conviction momentum.** — This filters momentum signals by liquidity, ensuring that price trends are supported by trading activity, effectively reducing the noise inherent in simple price-only trend metrics.
2. **Applied beta-neutralization via explicit subtraction of market exposure using REGBETA(return, market_return, 30).** — This explicitly removes market beta correlation, which was identified as a source of performance drag in the beta-neutral book (b2_net_pnl), ensuring the factor maps to idiosyncratic stock-specific skill.

