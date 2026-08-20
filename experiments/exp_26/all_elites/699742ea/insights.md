# Factor `699742ea` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a1ae36e8`; explore=`63e90003`; inspirations=`17228ac6`, `080410b2`

## Why this mutation
I integrated decay-weighted Parkinson volatility and a Brent-trend macro filter to improve regime-switching robustness and MDD, addressing the high signal turnover and poor Martin ratio of the parent. By refining the volatility dampening and adding a trend-consensus filter, I enhanced the signal's information quality while maintaining its structural advantages.

## Insights used
- The volatility dampener (Parkinson range gate) uses a 60-day mean. Improve MDD by replacing the 60-day mean with a decay-weighted Parkinson volatility, better reflecting recent risk shifts.
- The macro_gate (RANK of USD/RUB trend) effectively reduces signal exposure during FX volatility, but relies on a simple 60-day window. Integrate Brent or RUONIA trends to improve regime-switching robustness.
- Current Martin ratio (-3.173) is poor. Add a 'trend consensus' filter (e.g., TS_SUM(SIGN(ret), 20)) to ensure the momentum component aligns with wider market breadth before taking positions.

## Concrete changes from the parent
1. **Implemented decay-weighted volatility gating for adaptive risk suppression.** — Replacing static rolling windows with decay-weighted mechanisms ensures that risk signals react faster to recent regime shifts, which improves capital preservation during sudden market stress.
2. **Introduced a trend-consensus filter to align signal direction with market breadth.** — Adding a sign-consistency check on recent returns ensures the momentum component only triggers when a significant portion of the universe supports the trend, filtering out idiosyncratic noise that degrades the Martin ratio.
3. **Integrated Brent crude oil trends into the macro-regime gate.** — Diversifying regime conditioning factors beyond simple FX trends captures a broader range of macro risks, which improves the resilience of the beta-neutral book to exogenous shocks.

