from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, ZSCORE, CORR, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Capture overnight information (Gap) with non-linear tail amplification
    # SIGNEDPOWER amplifies extreme gap moves to signal stronger reversal potential
    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
    gap_ranked = SIGNEDPOWER(RANK(gap), 2.0)
    
    # 2. Abnormal volume calculation to condition on liquidity
    # Normalizing volume against a 60-day mean reduces sensitivity to outliers
    abn_vol = volume / (TS_MEAN(volume, 60) + 1e-9)
    
    # 3. Execution pressure from VWAP-close divergence
    # Captures transient micro-friction; deviation from VWAP as a reversal indicator
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 4. Construct signals using longer 60-bar decay-weighted windows
    # Lengthening decay to 60 bars stabilizes the factor and reduces turnover costs
    # Decoupling components: use separate decay scales for gap-flow and price-pressure
    gap_signal = DECAYLINEAR(CORR(gap_ranked, RANK(abn_vol), 60), 60)
    pressure_signal = RANK(vwap_pressure)
    
    # 5. Integrate components for reversal exploitation with weighted influence
    # Combining the decoupled signals into the final alpha score
    raw_factor = gap_signal - (0.5 * pressure_signal)
    
    # 6. Final cross-sectional normalization ensures stability and market neutrality
    return ZSCORE(raw_factor)