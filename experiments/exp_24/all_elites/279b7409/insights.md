# Factor `279b7409` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`5feb9d58`; explore=`f49455ab`; inspirations=`926bd9cd`, `6225a488`

## Why this mutation
I am replacing the high-turnover SMA-based momentum with a microstructure-informed volume-price divergence mechanism. By combining VWAP-to-Close price pressure with a decay-smoothed volume-return correlation, I address the high style correlation and turnover issues identified in the parent programs.

## Insights used
- [strategy_mutation][harmful][high]: Current momentum-based MA-difference signal suffers from high signal turnover (51.7) and poor RankIC. The mechanism is a clone of saturated momentum strategies; replace close-based MA with volume-weighting or volatility-adjusted price metrics.
- [mechanism_diversification][beneficial][high]: The factor utilizes raw price deviation. Incorporate volume-based interactions like volume-price correlation or VWAP pressure to capture liquidity-sensitive anomalies distinct from pure price trends.
- [strategy_mutation][beneficial][high]: The factor lacks residualization; the B2 Sharpe (-0.073) is negative. Incorporate beta-neutralization by subtracting REGBETA(ret, mkt_ret, 250) * mkt_ret to align the factor with the target BETA-RESIDUAL return.

## Concrete changes from the parent
1. **Replaced pure price-level momentum with a VWAP pressure metric smoothed by DECAYLINEAR to lower turnover.** — Pure price levels are prone to noise and high turnover. VWAP pressure measures the discrepancy between execution cost and closing price, providing a more robust microstructure-based signal that naturally exhibits lower turnover.
2. **Added beta-neutralization by subtracting the trailing 250-bar market beta regression from the final factor.** — The target metric is beta-residual return. By explicitly removing market beta, we align the factor's cross-sectional ranking with the objective function, improving the B2 Sharpe.

