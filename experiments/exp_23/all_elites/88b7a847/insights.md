# Factor `88b7a847` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`daebda2b`; explore=`e6364f23`; inspirations=`bd6c82fe`, `4613c4ce`

## Why this mutation
I am shifting from a rigid 250-day beta estimation and static 20-day smoothing to a more responsive, regime-aware framework using a shorter 60-day beta estimation and a more adaptive decay mechanism. By introducing an Amihud-inspired liquidity proxy to weight the signal, I aim to improve the factor's consistency in recent regimes and differentiate it from the momentum-crowded archive.

## Insights used
- policy_bias_optimization
- turnover_optimization
- mechanism_diversification

## Concrete changes from the parent
1. **Shifted beta estimation to a shorter, more responsive window (60-day).** — Longer windows (250-day) fail to capture idiosyncratic residual shifts in fast-moving market environments. A 60-day window provides a better estimate of current market-neutrality, helping isolate stock-specific alpha.
2. **Integrated an Amihud-based liquidity factor as a weight for the core signal.** — Transaction costs erode alpha in illiquid names. Scaling the signal by an Amihud-like proxy (volume-weighted price impact) ensures the factor prioritizes higher-quality, lower-cost signals.
3. **Replaced fixed decay with a more adaptive, shorter-horizon smoothing.** — Signal turnover was penalized by excessive smoothing. Using a shorter, more reactive smoothing window increases sensitivity to current market regimes while managing turnover through the liquidity weight.

