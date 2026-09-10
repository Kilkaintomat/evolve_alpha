"""Frozen blocked development split; selection/test dates never enter evolution fitness."""
from __future__ import annotations
import hashlib,json,os,random
from pathlib import Path
import numpy as np
import pandas as pd

DEFAULT_SEED=20260909
def make_manifest(seed: int=DEFAULT_SEED, last_year: int=2021) -> dict:
 rng=random.Random(seed)
 blocks=[]
 for year in range(2014,last_year+1):
  admitted_quarter=rng.randrange(1,5)
  for q in range(1,5):
   start=pd.Timestamp(year=year,month=1+3*(q-1),day=1)
   end=start+pd.DateOffset(months=3)
   blocks.append({"id":f"{year}Q{q}","start":str(start.date()),"end_exclusive":str(end.date()),"role":"admission" if q==admitted_quarter else "evolution"})
 payload={"version":2,"seed":seed,"development_start":"2014-01-01","development_end_exclusive":f"{last_year+1}-01-01","reserved_2022":last_year<2022,"test_start":"2023-01-01","test_end_exclusive":"2025-01-01","purge_bars":50,"horizon_bars":10,"rebalance_bars":10,"fitness_block_dispersion_penalty":0.5,"selection_fdr_q":0.10,"selection_positive_pair_fraction":0.75,"selection_positive_block_fraction":0.625,"selection_max_factors":32,"selection_max_abs_correlation":0.85,"min_ic_observations_per_block":30,"min_coverage_per_block":0.5,"require_all_blocks":True,"blocks":blocks}
 payload.update(version=3,min_valid_ic_fraction_per_block=.8,
                selection_hourly_hac_lags=50,selection_session_hac_lags=5,
                selection_alternative="greater",selection_fdr_method="bh",
                monitor_every_epochs=5,monitor_top_n=16,planned_epochs=30)
 payload["sha256"]=hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()
 return payload

def load_manifest(path: str | Path | None=None) -> dict:
 path=Path(path or os.environ["ALPHA_ROBUST_MANIFEST"])
 value=json.loads(path.read_text())
 expected=value["sha256"];raw={k:v for k,v in value.items() if k!="sha256"}
 actual=hashlib.sha256(json.dumps(raw,sort_keys=True).encode()).hexdigest()
 if actual!=expected:raise ValueError("Frozen split manifest hash mismatch")
 return value

def block_indices(dates: pd.DatetimeIndex, manifest: dict, role: str, *, purge: bool=True):
 dates=pd.DatetimeIndex(dates)
 out=[]
 for block in manifest["blocks"]:
  if block["role"]!=role:continue
  ix=np.flatnonzero((dates>=pd.Timestamp(block["start"])) & (dates<pd.Timestamp(block["end_exclusive"])))
  if purge:
   n=int(manifest["purge_bars"])
   ix=ix[n:-n] if len(ix)>2*n else np.array([],dtype=int)
  if len(ix):out.append((block["id"],ix))
 return out

def role_mask(dates, manifest, role):
 out=np.zeros(len(dates),dtype=bool)
 for _,ix in block_indices(dates,manifest,role):out[ix]=True
 return out

def assert_forward_disjoint(dates,manifest):
 a=role_mask(dates,manifest,"evolution");b=role_mask(dates,manifest,"admission")
 if (a&b).any():raise AssertionError("Overlapping development roles")
 h=int(manifest["horizon_bars"])+1
 for role,mask in [("evolution",a),("admission",b)]:
  for block,ix in block_indices(dates,manifest,role):
   end=next(x["end_exclusive"] for x in manifest["blocks"] if x["id"]==block)
   if ix[-1]+h>=len(dates) or dates[ix[-1]+h]>=pd.Timestamp(end):
    raise AssertionError("Forward labels cross a role boundary")
 return True


def required_block_means(ic, coverage, dates, manifest, role, *, segments=None):
    """Require the same complete set of historical blocks for every candidate."""
    dates = pd.DatetimeIndex(dates)
    segments = block_indices(dates, manifest, role) if segments is None else segments
    expected = [b["id"] for b in manifest["blocks"] if b["role"] == role]
    actual = [name for name, _ in segments]
    if not expected or actual != expected:
        raise ValueError(f"Incomplete {role} calendar: expected {expected}, got {actual}")
    aligned = ic.reindex(dates)
    coverage = np.asarray(coverage, dtype=float)
    if coverage.shape != (len(dates),):
        raise ValueError("Coverage must have one value per market timestamp")
    means = []
    for name, ix in segments:
        values = aligned.iloc[ix].to_numpy(dtype=float)
        valid = values[np.isfinite(values)]
        observed_coverage = coverage[ix]
        if (len(valid) < manifest["min_ic_observations_per_block"]
                or len(valid) < len(ix) * manifest.get("min_valid_ic_fraction_per_block", 0.)
                or not np.isfinite(observed_coverage).all()
                or observed_coverage.mean() < manifest["min_coverage_per_block"]):
            raise ValueError(f"Insufficient factor observations or coverage in {name}")
        means.append(float(valid.mean()))
    return np.asarray(means, dtype=float)
