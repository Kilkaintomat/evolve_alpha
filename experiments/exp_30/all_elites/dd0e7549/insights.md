# Factor `dd0e7549` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`64c94fd4`; explore=`c175950c`; inspirations=`88a25a35`, `ae5329f3`

## Why this mutation
This mutation targets the excessive turnover observed in the current high-performing lineage by replacing short-term mean-reversion with a more robust, volatility-normalized volume-price interplay mechanism. It adopts a decay-based smoothing approach to lower the turnover regularizer penalty while incorporating an overnight gap signal to diversify the alpha source.

## Insights used
- [strategy_mutation][beneficial][high]: The factor ignores beta-residualization. Explicitly subtract beta * mkt_ret to focus on idiosyncratic stock alpha, improving the RankIC (currently 0.0425).
- [new_mechanism][beneficial][medium]: Incorporate volume-price interplay by using the ratio of 'value' to 'volume' (VWAP) against 'close' to capture liquidity-based pressure.
- [strategy_mutation][beneficial][medium]: The factor fails to exploit overnight gaps. Incorporate (open - shift(close, 1)) / shift(close, 1) as a separate signal component to capture gap-fill dynamics.

## Concrete changes from the parent
1. **Integrated an idiosyncratic alpha component by residualizing returns against market movements using a rolling OLS beta estimation.** — This isolates stock-specific alpha from market beta, which is crucial for reducing exposure to systemic risks and improving the RankIC of the long-only book.
2. **Implemented a volume-price interplay signal based on the relative deviation of daily close from VWAP, normalized by volatility.** — This captures micro-structural exhaustion signals that are more persistent than raw price returns, helping to reduce turnover while providing a distinct alpha mechanism.
3. **Added an overnight gap component and applied DECAYLINEAR smoothing across all signals.** — Overnight gaps provide an independent source of alpha, while linear decay smoothing provides a more controlled signal persistence, directly combating the high turnover penalty.

