"""End-to-end separation test with synthetic prices, never real test data."""
import importlib.util,json,sys
from pathlib import Path
import pytest
import numpy as np
import pandas as pd
from foundation.development_protocol import make_manifest

@pytest.mark.parametrize("book_name", ["b1", "b2"])
@pytest.mark.parametrize("fail_during_report", [False, True])
def test_freezes_membership_before_test_access(tmp_path,monkeypatch,fail_during_report,book_name):
 monkeypatch.setenv("ALPHA_FITNESS_BOOK",book_name)
 spec=importlib.util.spec_from_file_location("robust_postrun_test",Path(__file__).parents[1]/"scripts/robust_postrun.py")
 mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 monkeypatch.setattr(mod,"ROOT",tmp_path)
 exp=tmp_path/"experiments/exp_32";folder=exp/"all_elites/toy";folder.mkdir(parents=True)
 (exp/"plots").mkdir();(exp/"exp_meta.json").write_text(json.dumps({"programs_stored":1}))
 (folder/"strategy.py").write_text('def entrypoint(panel):\n return panel["close"].unstack("secid")\n')
 dates=pd.bdate_range("2013-01-01","2024-12-31");names=[f"S{i:02d}" for i in range(20)]
 idx=pd.MultiIndex.from_product([dates,names],names=["begin","secid"])
 rng=np.random.default_rng(12);ret=np.tile(np.linspace(-.001,.001,20),(len(dates),1))+rng.normal(0,.001,(len(dates),20))
 panel=pd.DataFrame({"ret":ret.ravel(),"close":np.tile(np.arange(1,21),len(dates)),"open":10.,"high":21.,"low":1.,"volume":1e8,"value":1e9,"ruonia":0.,"mkt_ret":0.},index=idx)
 market=rng.normal(0,.001,len(dates));panel["mkt_ret"]=np.repeat(market,20);panel["ret"]+=panel["mkt_ret"]
 manifest=make_manifest();manifest["purge_bars"]=2
 monkeypatch.setattr(mod,"load_manifest",lambda:manifest)
 calls=[]
 def load(partition,**kwargs):
  calls.append(partition)
  if partition=="train_val":
   frozen=exp/"robust/frozen_selection.json"
   assert frozen.exists(),"Test accessed before a complete selection was saved"
   payload=json.loads(frozen.read_text())
   assert len(payload["selected"])==1
   assert payload["selected"][0]["sign"]==1
   return panel
  assert partition=="train"
  return panel[panel.index.get_level_values("begin")<"2022-01-01"]
 monkeypatch.setattr(mod,"load_panel",load)
 monkeypatch.setattr(sys,"argv",["robust_postrun.py","--exp","32"])
 if fail_during_report:
  original_finish=mod.finish_report
  def fail(*args):raise RuntimeError("Simulated plot writer failure")
  monkeypatch.setattr(mod,"finish_report",fail)
  with pytest.raises(RuntimeError,match="plot writer failure"):mod.main()
  assert (exp/"robust/test_result.json").exists()
  assert not (exp/"robust/result.json").exists()
  assert calls==["train","train_val"]
  monkeypatch.setattr(mod,"finish_report",original_finish)
 mod.main()
 result=json.loads((exp/"robust/result.json").read_text())
 assert result["status"]=="tested_frozen_selection"
 assert result["fitness_book"]==book_name
 if book_name=="b2":
  continuous=pd.read_csv(exp/"robust/continuous_curves.csv",index_col=0,parse_dates=True)
  assert continuous.index.min().year==2014
  assert continuous.index.max().year==2024
  assert result["continuous"]["full"]["top_k"]==3
  assert result["continuous"]["full"]["liquidated_at_block_end"] is False
 assert calls==["train","train_val"]
 curve=pd.read_csv(exp/"robust/test_curves.csv",index_col=0,parse_dates=True)
 assert curve.index.min()>=pd.Timestamp("2023-01-01")
 assert curve.index.max()<pd.Timestamp("2025-01-01")
 assert (exp/"robust/report.html").exists()
 # Completion is idempotent and cannot silently trigger a second selection/test.
 mod.main()
 assert calls==["train","train_val"]
