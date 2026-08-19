# Factor `89f606d0` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`88afc093`; explore=`cf3b6caa`; inspirations=`57160801`, `6fdaac26`

## Why this mutation
I am replacing the static spread proxy with a volume-weighted microstructure measure to address the high style correlation and excessive turnover. By combining the spread proxy with a relative turnover ratio and increasing the EMA decay to 60 bars, I aim to create a more persistent, liquidity-sensitive signal that differentiates from standard volatility factors.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_optimization][fragile][high]
- [mechanism_design][beneficial][medium]

## Concrete changes from the parent
1. **Integrated an abnormal volume component into the microstructure spread measure to create a liquidity-conditioned reversal factor.** — Standard volatility proxies are style-correlated; adding a volume-based weight helps identify microstructure stress vs. noise, reducing style overlap and improving the signal's information content.
2. **Increased the EMA smoothing window from 20 to 60 bars and used DECAYLINEAR to improve signal persistence.** — Short smoothing windows contribute to high signal churn and turnover penalties; longer, decaying windows increase signal autocorrelation and reduce execution costs in the 3bp-commission environment.

