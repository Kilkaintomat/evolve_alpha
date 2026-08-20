# Factor `4c9321b0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`61e7879c`; explore=`23b5bf89`; inspirations=`0d6ac053`, `549f42c9`

## Why this mutation
Acting on insights to reduce excessive smoothing and address binary regime masking, I replaced the extremely long DECAYLINEAR windows and binary market mask with more responsive, continuous mechanisms. This should lower turnover drag and better capture intraday information flow while smoothing market-regime transitions.

## Insights used
- The signal smoothing (DECAYLINEAR 504/756) is overly aggressive, causing high lag (IC decay 40.0) and high turnover. Reduce smoothing windows to 126/252 to improve information capture for the fitness function.
- Regime mask (mkt_mom >= 0) is too binary. Replace with a continuous sigmoid of mkt_mom to allow smoother transitions and reduce noise during market reversals.

## Concrete changes from the parent
1. **Reduced signal smoothing horizon from [504, 756] to [126, 252].** — High lag in signal processing was causing poor information decay and high turnover. Reducing the smoothing windows allows for faster adaptation to alpha signals while still maintaining sufficient stability.
2. **Replaced binary market regime mask with a sigmoid-based continuous regime filter applied to market momentum.** — Binary masks introduce abrupt noise during market reversals. A sigmoid filter (using tanh) provides a continuous transition for market participation, reducing churn and improving signal stability.

