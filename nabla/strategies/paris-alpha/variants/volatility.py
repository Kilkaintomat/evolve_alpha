"""Fixed entry filter; no change to WF search or the portfolio evaluator."""
import pandas as pd


def entry_allowed(frame,parameters,features):
    if not parameters.get('enabled',True):return pd.Series(True,index=frame.index)
    window=int(parameters.get('window',20))
    quantile=float(parameters.get('quantile',0.75))
    if window<2 or not 0<quantile<1:raise ValueError('Invalid volatility parameters')
    # All measurements end before decision date; no full-sample percentile.
    vol=frame.log_ratio.diff().rolling(window,min_periods=window).std().shift(1)
    threshold=vol.expanding(min_periods=window).quantile(quantile).shift(1)
    return vol.le(threshold).fillna(False)
