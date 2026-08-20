# Factor `ea667da2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7163e5d4`; explore=`78faec58`; inspirations=`f018ed6f`, `f66f2c59`

## Why this mutation
I am introducing a dynamic volume-price divergence mechanism to replace the static correlation and applying a adaptive GARCH-like volatility persistent gate to filter regime shifts. This preserves the high-performing residual momentum core while directly addressing the identified rigidities and high autocorrelation in volatility-gated signal components.

## Insights used
- Factor autocorrelation is 0.941, indicating excessive stability. The signal is too slow, causing poor adaptation to recent market regime shifts. Reduce DECAYLINEAR period from 12 or replace with shorter-term responsive components.
- Introduce a new 'volume-price divergence' mechanism by comparing the change in volume relative to price returns. This captures institutional accumulation/distribution patterns better than simple vp_corr.
- The Parkinson regime gate (regime_gate) filters extreme vol regimes but does not account for volatility clustering. Incorporate a GARCH-like persistence measure to improve the filtering of high-volatility regimes.

## Concrete changes from the parent
1. **Replaced static CORR(ret, val, 20) with a dynamic volume-price divergence signal measured as the ZSCORE of the ratio of price return to volume change.** — Simple correlation often fails to capture the 'divergence' characteristic of institutional accumulation/distribution. ZSCORING the price-to-volume ratio creates a cross-sectionally comparable measure of relative intensity.
2. **Replaced static Parkinson regime gate with a persistence-aware volatility gate by smoothing the volatility proxy with an exponential weighted moving average (EMA) of the squared Parkinson range.** — Volatility clusters; a simple DECAYLINEAR filter reacts to spikes but fails to identify persistent high-volatility regimes. EMA smoothing captures the 'memory' of the current volatility environment, preventing over-trading during transition phases.
3. **Reduced final signal smoothing window from 12 to 8 bars.** — Lowering the decay window improves responsiveness to short-term alpha signals as highlighted by the high autocorrelation observed in the parent program.

