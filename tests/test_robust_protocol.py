import os
import numpy as np
import pandas as pd
import pytest
from foundation.development_protocol import make_manifest,role_mask,assert_forward_disjoint
from foundation.blocked_selection import fdr_mask,combinatorial_summary,block_nw_test
from factor_portfolio.prepared_b1 import PreparedBook,simulate_prepared,metric_card
from factor_research.ic_metrics import _xs_corr

def toy(n=10):
 d=pd.date_range("2020-01-01",periods=n,freq="h");names=pd.Index(["A","B"])
 z=np.zeros((n,2));ones=np.ones((n,2))
 return PreparedBook(d,names,z,ones.astype(bool),ones.astype(bool),ones,ones,np.zeros(n)),pd.DataFrame(ones,index=d,columns=names)

def test_first_purchase_and_exit_cost():
 d,f=toy();r=simulate_prepared(d,f,[("block",np.arange(1,10))],k=2,fee=.01,rebalance_every=10,liquidate=True,absolute_adv_cap=False)
 assert r["metrics"]["net_pnl"]==pytest.approx(.99/1.01-1)
 assert r["metrics"]["max_drawdown"]==pytest.approx(1-.99/1.01)
 assert r["net"].iloc[0]==pytest.approx(1/1.01-1)
 assert r["net"].iloc[-1]==pytest.approx(-.01)

def test_future_signal_does_not_change_past():
 d,f=toy(40);f.iloc[:,1]=2
 a=simulate_prepared(d,f,absolute_adv_cap=False)
 f.iloc[25:]=1000
 b=simulate_prepared(d,f,absolute_adv_cap=False)
 pd.testing.assert_series_equal(a["net"].iloc[:26],b["net"].iloc[:26])

def test_disjoint_manifest_reproducible_and_purged():
 d=pd.date_range("2013-01-01","2021-12-31",freq="h")
 m=make_manifest();assert m==make_manifest()
 assert sum(x["role"]=="admission" for x in m["blocks"])==8
 assert_forward_disjoint(d,m)
 assert not (role_mask(d,m,"admission")&role_mask(d,m,"evolution")).any()

def test_pair_paths_not_independent_sample_count():
 c=combinatorial_summary(np.arange(1,9))
 assert c["paths"]==28 and c["independent_blocks"]==8 and c["positive_fraction"]==1

def test_fdr_counts_all_tried_programs():
 assert fdr_mask([.001,.01],2).all()
 assert not fdr_mask([.001,.01],1000).any()

def test_block_nw_ignores_cross_block_pairs():
 x=np.random.default_rng(10).normal(size=(8,200))
 a=block_nw_test(x);b=block_nw_test(x[::-1])
 assert a["t"]==pytest.approx(b["t"])

def test_pairwise_rank_with_missing_names():
 x=pd.DataFrame([list(range(20))])
 y=pd.DataFrame([[20-n if n%3 else np.nan for n in range(20)]])
 expected=x.iloc[0].corr(y.iloc[0],method="spearman")
 assert _xs_corr(x,y,method="spearman").iloc[0]==pytest.approx(expected)

def test_metric_compounding_and_drawdown_initial_capital():
 r=metric_card([-.01,.02,-.03])
 assert r["net_pnl"]==pytest.approx(.99*1.02*.97-1)
 assert r["max_drawdown"]==pytest.approx(.03)
