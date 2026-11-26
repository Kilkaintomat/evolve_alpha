"""Prior-day volume of both legs vs prior rolling medians; fixed parameters."""
import numpy as np
import pandas as pd


def entry_allowed(frame,parameters,features):
    if not parameters.get('enabled',True):return pd.Series(True,index=frame.index)
    if features is None:raise ValueError('Relative-volume candidate requires a volume sidecar')
    symbols=parameters['symbols']; window=int(parameters.get('window',20))
    minimum=float(parameters.get('minimum_ratio',0.8))
    if len(set(symbols))!=2 or window<2 or not np.isfinite(minimum) or minimum<0:raise ValueError('Invalid relative-volume parameters')
    if not {'date','symbol','volume'}<=set(features):raise ValueError('Volume sidecar schema mismatch')
    if features.duplicated(['date','symbol']).any():raise ValueError('Duplicate volume observations')
    if not np.isfinite(features.volume).all() or (features.volume<0).any():
        raise ValueError('Invalid volume observations')
    table=features.pivot(index='date',columns='symbol',values='volume').reindex(frame.index)
    if any(symbol not in table for symbol in symbols):raise ValueError('Missing volume symbol')
    values=table[symbols]
    if (values<0).any().any():raise ValueError('Negative volume')
    prior=values.shift(1)
    benchmark=values.shift(2).rolling(window,min_periods=window).median()
    return (prior/benchmark.where(benchmark>0)).ge(minimum).all(axis=1).fillna(False)
