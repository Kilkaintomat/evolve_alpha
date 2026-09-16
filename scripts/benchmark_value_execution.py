"""Small deterministic TRAIN-only execution benchmark, never used for selection."""
from pathlib import Path
import argparse, importlib.util, json, subprocess, sys, time
import numpy as np
import pandas as pd
from factor_portfolio.prepared_b1 import PreparedBook
from factor_portfolio.prepared_b2 import PreparedB2, simulate_prepared_b2

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--cached-study",type=Path,required=True)
    ap.add_argument("--output",type=Path,required=True)
    args=ap.parse_args();root=Path(__file__).resolve().parents[1]
    a=args.cached_study/"arrays";cal=json.loads((a/"calendar.json").read_text())
    dates=pd.DatetimeIndex(cal["dates"]);names=pd.Index(cal["names"],name="secid")
    stop=min(3500,int(np.searchsorted(dates,pd.Timestamp("2022-01-01"))))
    dates=dates[:stop]
    def array(name):return np.load(a/(name+".npy"),mmap_mode="r")[:stop].copy()
    book=PreparedBook(dates,names,array("ret"),array("universe"),array("tradeable"),
                      array("caps"),array("adv_notional"),array("ruonia"))
    data=PreparedB2(book,array("beta"),array("market"))
    source=subprocess.check_output(["git","show","88dc2ed:src/factor_portfolio/prepared_b2.py"],cwd=root,text=True)
    oldfile=root/".tmp/benchmark_legacy_b2.py";oldfile.write_text(source)
    spec=importlib.util.spec_from_file_location("benchmark_legacy_b2",oldfile)
    mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
    out=[]
    files=sorted((args.cached_study/"raw_factors").glob("*.parquet"))[:3]
    for fpath in files:
        f=pd.read_parquet(fpath).reindex(index=dates,columns=names)
        records={}
        for label,options in [("historical",{}),("partial_membership",{"weighting":"membership"}),("partial_signal",{"weighting":"signal"})]:
            func=mod.simulate_prepared_b2 if label=="historical" else simulate_prepared_b2
            t=time.perf_counter()
            r=func(data,f,rebalance_every=2,n_drop=1,rank_buffer=2,**options)
            records[label]={"seconds":time.perf_counter()-t,"metrics":r["metrics"]}
            assert np.allclose(r["net"],r["gross_returns"]-r["fee_returns"],atol=1e-12)
        # Full historical reproduction is explicitly available as suspension_policy=block.
        old=mod.simulate_prepared_b2(data,f,rebalance_every=2,n_drop=1,rank_buffer=2)
        new=simulate_prepared_b2(data,f,rebalance_every=2,n_drop=1,rank_buffer=2,suspension_policy="block")
        delta=float(np.max(np.abs(old["net"].to_numpy()-new["net"].to_numpy())))
        assert delta<1e-12,delta
        out.append({"factor_file":fpath.name,"legacy_max_abs_return_difference":delta,"modes":records})
        print(fpath.name[:12],{k:round(v["seconds"],3) for k,v in records.items()},flush=True)
    payload={"data_start":str(dates[0]),"data_end":str(dates[-1]),"bars":len(dates),
             "purpose":"execution correctness and timing only; three predetermined TRAIN examples",
             "results":out}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(payload,indent=2,default=str))
if __name__=="__main__":main()
