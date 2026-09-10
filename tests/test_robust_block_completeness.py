"""Reject selective availability: every factor faces identical frozen quarters."""
import numpy as np
import pandas as pd
import pytest
from foundation.development_protocol import make_manifest,block_indices,required_block_means


def fixture():
    manifest=make_manifest()
    manifest["purge_bars"]=2
    dates=pd.DatetimeIndex(np.concatenate([
        pd.date_range(b["start"],periods=64,freq="h").to_numpy()
        for b in manifest["blocks"]
    ]))
    return manifest,dates,pd.Series(.03,index=dates),np.ones(len(dates))


@pytest.mark.parametrize("role,count", [("evolution",24),("admission",8)])
def test_every_frozen_block_required(role,count):
    m,d,ic,cov=fixture()
    assert len(required_block_means(ic,cov,d,m,role))==count


def test_one_missing_quarter_cannot_be_ignored():
    m,d,ic,cov=fixture()
    _,ix=block_indices(d,m,"evolution")[5]
    ic.iloc[ix]=np.nan
    with pytest.raises(ValueError,match="Insufficient"):
        required_block_means(ic,cov,d,m,"evolution")


def test_thirty_valid_hours_cannot_represent_a_whole_quarter():
    m,d,ic,cov=fixture()
    _,ix=block_indices(d,m,"evolution")[5]
    ic.iloc[ix[30:]]=np.nan
    with pytest.raises(ValueError,match="Insufficient"):
        required_block_means(ic,cov,d,m,"evolution")


def test_four_good_quarters_are_not_a_complete_evaluation():
    m,d,ic,cov=fixture()
    for _,ix in block_indices(d,m,"evolution")[4:]:ic.iloc[ix]=np.nan
    with pytest.raises(ValueError,match="Insufficient"):
        required_block_means(ic,cov,d,m,"evolution")


def test_global_coverage_cannot_hide_one_bad_quarter():
    m,d,ic,cov=fixture()
    _,ix=block_indices(d,m,"evolution")[5]
    cov[ix]=.1
    assert cov.mean()>.9
    with pytest.raises(ValueError,match="coverage"):
        required_block_means(ic,cov,d,m,"evolution")


def test_missing_calendar_block_is_an_error():
    m,d,ic,cov=fixture()
    bad=next(b for b in m["blocks"] if b["role"]=="evolution")
    keep=~((d>=bad["start"]) & (d<bad["end_exclusive"]))
    with pytest.raises(ValueError,match="Incomplete"):
        required_block_means(ic.loc[keep],cov[keep],d[keep],m,"evolution")
