# Factor `164a27db` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`08fe2606`; explore=`9e706caf`; inspirations=`c8c6f878`, `4ec097d3`

## Why this mutation
I am combining the structural microstructure-liquidity-macro model of Parent 1 with the granular gap-based microstructure insights from Parent 2 to improve signal persistence. By smoothing components with extended decay windows and normalizing cross-sectional signatures, I expect to reduce turnover friction while maintaining robust beta-neutral performance.

## Insights used
- Current signal turnover (33.9) is higher than desired (~10). The DECAYLINEAR(40) is insufficient. Increase the decay window or apply a non-linear smoothing function to damp the raw_signal before ranking.
- The VWAP pressure (close/vwap - 1) is a standard microstructure signal. Replacing this with a volume-weighted return skew or OPG-gap measure could reduce correlation to style anchors (0.641) and improve diversification.
- The macro_multiplier uses USDRUB trend to scale signals. Introduce Brent oil price or RUONIA rate differentials to better capture regime-specific risk, as MOEX is sensitive to energy and interest rate shocks.

## Concrete changes from the parent
1. **Expanded the signal decay mechanism and integrated an exogenous Brent oil trend multiplier.** — Increasing the decay window from 40 to 60 days directly addresses high signal churn. Incorporating Brent trend alongside USDRUB recognizes that MOEX sensitive names vary between currency and commodity regime exposure, improving diversification.
2. **Replaced simple VWAP pressure with a volume-weighted gap-intraday composite signal.** — Standard pressure signals are highly crowded. By incorporating an overnight gap persistence measure and cross-sectional normalization via ZSCORE, we reduce style anchor correlation and improve signal quality.

