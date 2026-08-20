# Factor `0197fb02` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`64c94fd4`; explore=`ae5329f3`; inspirations=`88a25a35`, `dc22626e`

## Why this mutation
The current program fails due to excessive turnover and lack of idiosyncratic alpha. By decomposing total return into an overnight gap component and an intraday VWAP-deviation component, and then neutralising against market returns, we directly address the microstructure inefficiencies and improve RankIC while stabilizing the turnover.

## Insights used
- High turnover (1760.3) destroys fitness via the 0.0025 penalty. The 6-bar mean ratio is too noisy. Switch to a lower-frequency mechanism or smooth the signal with a longer decay.
- The factor ignores beta-residualization. Explicitly subtract beta * mkt_ret to focus on idiosyncratic stock alpha, improving the RankIC (currently 0.0425).
- Incorporate (open - shift(close, 1)) / shift(close, 1) as a separate signal component to capture gap-fill dynamics.

## Concrete changes from the parent
1. **Decomposed the signal into overnight gap and intraday VWAP-deviation components.** — Separating overnight and intraday dynamics captures distinct microstructure anomalies; the gap represents overnight information, while VWAP deviation captures intraday execution inefficiency.
2. **Beta-residualized all returns using a 250-bar rolling OLS.** — Subtracting the market beta component isolates idiosyncratic alpha, which directly improves the RankIC against beta-residual forward returns.
3. **Applied DECAYLINEAR(60) smoothing to the combined signal.** — Increasing the smoothing window reduces daily signal churn, mitigating the 0.0025 annual turnover penalty.

