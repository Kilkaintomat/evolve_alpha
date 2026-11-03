"""Latest prior-close signals and a fixed loan rate in the weekly protocol."""
import numpy as np
import pandas as pd
from scripts import open_study_liq90_weekly_20261103 as weekly


def test_weekly_signal_refresh_uses_friday_for_monday_without_a_week_of_lag(monkeypatch):
    dates=pd.bdate_range('2025-01-06',periods=11)
    score=pd.DataFrame(np.tile(np.arange(20.),(len(dates),1)),index=dates)
    score.iloc[4:]=-score.iloc[4:]
    universe=score.notna()
    monkeypatch.setattr(weekly.v.h,'SELECTED',['F20_SN'])
    monkeypatch.setattr(weekly.v.h,'books_for',lambda key,panel: ({'weekly':score.to_numpy()*0},score,universe))
    books=weekly.weekly_targets({'close':score})
    assert books['F20_SN'][4,0]>0 and books['F20_SN'][4,19]<0
    np.testing.assert_array_equal(books['POOL_EQUAL'],books['F20_SN'])


def test_weekly_spec_preserves_fixed_short_rate_and_separates_saved_results():
    a=weekly.specification();b=weekly.specification()
    assert a['config']['execution']['weekly_only'] is True
    assert a['config']['execution']['borrow_rate']==.02
    assert not a['config']['stock_loan_stressed']
    assert a['config']['paired_2025_run_id']!=b['config']['paired_2025_run_id']
    assert a['config']['output_dir']!=b['config']['output_dir']
    assert all('нет стоимости шорта' not in text for text in a['config']['limitations'])
