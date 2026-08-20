# Factor `9c8944fb` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`2b694a72`; explore=`dab5889d`; inspirations=`45e6fcff`, `d7ec2147`

## Why this mutation
The parent had an extreme lag (autocorr 1.0) and poor residual-book performance. I introduced an overnight-gap component and replaced the rigid 60-day smoothing with a more dynamic 20-day decay, forcing the signal to capture faster microstructure dynamics while maintaining idiosyncratic focus via residualization.

## Insights used
- strategy_mutation
- mechanism_expansion
- parameter_tuning

## Concrete changes from the parent
1. **Integrated an overnight-gap term (Close[t-1] vs Open[t]) as a new signal component; cross-sectionally ranked and added to the existing microstructure signal.** — Institutional price discovery often manifests during the overnight session; this adds a unique source of alpha distinct from intraday VWAP-divergence, helping to diversify style away from pure-intraday metrics.
2. **Reduced smoothing window from 60 to 20 days and replaced standard rolling mean with a shorter, more responsive decay horizon.** — The 60-day window was saturating the signal and causing extreme staleness (autocorr 1.0). A 20-day window increases sensitivity to recent microstructure shifts, which is essential for catching fast-decaying signals.
3. **Applied explicit REGBETA residualization to the entire signal construction.** — The parent's beta-neutral book (B2) performed poorly, indicating the signal was capturing market-beta noise. Forcing residualization ensures the ranking is based purely on stock-specific idiosyncratic factors.

