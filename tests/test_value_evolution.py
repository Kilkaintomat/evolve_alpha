import asyncio
import json
from types import SimpleNamespace
import numpy as np
import pandas as pd
import pytest
from factor_portfolio.value_allocation import signal_weights, fund_partial
from factor_portfolio.beta_neutral import membership_weights
from factor_portfolio.prepared_b1 import PreparedBook
from factor_portfolio.prepared_b2 import PreparedB2, simulate_prepared_b2
from foundation.quality_monitor import ensemble_blend, signal_component


def fixture():
    dates=pd.date_range("2020-01-01",periods=8,freq="h")
    names=pd.Index(list("ABCDEFGHIJKL"),name="secid")
    shape=(8,12)
    b=PreparedBook(dates,names,np.zeros(shape),np.ones(shape,bool),
                   np.ones(shape,bool),np.ones(shape),np.ones(shape),np.zeros(8))
    return PreparedB2(b,np.ones(shape),np.zeros(8)),pd.DataFrame(
        np.tile(np.arange(12.,0.,-1.),(8,1)),index=dates,columns=names)


def test_magnitude_information_and_affine_invariance():
    a=np.array([9.,5.,2.,-1.,-4.,-7.]); b=np.ones(6)
    w,ok,_=signal_weights(set(range(6)),a,b,6)
    changed,_,_=signal_weights(set(range(6)),a**3,b,6)
    transformed,_,_=signal_weights(set(range(6)),a*7+11,b,6)
    assert ok and not np.allclose(w,changed)
    np.testing.assert_allclose(w,transformed,atol=1e-12)
    assert abs(w.sum())<1e-10 and abs(b@w)<1e-10
    assert np.abs(w).max()<=.2+1e-12 and np.abs(w).sum()<=1+1e-12
    legacy,*_=membership_weights({0,1,2},{3,4,5},b,6)
    assert len(np.unique(np.round(w,10)))>len(np.unique(np.round(legacy,10)))


def test_constant_signal_goes_to_cash_and_weights_move_without_rank_change():
    data,f=fixture()
    first=simulate_prepared_b2(data,f,[( "x",np.arange(1,4))],weighting="signal",fee=0,rebalance_every=1,trace=True)
    f.iloc[1:]=f.iloc[1:]**3
    second=simulate_prepared_b2(data,f,[("x",np.arange(1,4))],weighting="signal",fee=0,rebalance_every=1,trace=True)
    assert first["positions"][0]==second["positions"][0]
    assert first["positions"][1]["holdings"]!=second["positions"][1]["holdings"]
    f[:]=1.
    empty=simulate_prepared_b2(data,f,weighting="signal",trace=True)
    assert empty["trades"]==[]


@pytest.mark.parametrize("weighting",["membership","signal"])
def test_freeze_only_one_resume_and_exact_cash_ledger(weighting):
    data,f=fixture()
    f.iloc[1:]=f.iloc[1:].to_numpy()[:,::-1]
    data.book.tradeable[2:4,0]=False
    result=simulate_prepared_b2(data,f,[("x",np.arange(1,6))],weighting=weighting,
                                rebalance_every=1,n_drop=3,trace=True)
    rows=result["positions"]
    assert rows[0]["holdings"]["A"]==rows[1]["holdings"]["A"]==rows[2]["holdings"]["A"]
    assert any(t["time"]==data.book.dates[2] and t["symbol"]!="A" for t in result["trades"])
    assert not any(t["time"] in data.book.dates[2:4] and t["symbol"]=="A" for t in result["trades"])
    assert any(t["time"]==data.book.dates[4] and t["symbol"]=="A" for t in result["trades"])
    assert result["metrics"]["partial_rebalances"]==2
    np.testing.assert_allclose(result["net"],result["gross_returns"]-result["fee_returns"],atol=1e-12)
    for row in rows:
        assert row["cash"]+sum(row["holdings"].values())==pytest.approx(row["equity"])
    assert all(t["execution_open_available"] for t in result["trades"])


def test_future_data_cannot_change_prefix():
    data,f=fixture()
    a=simulate_prepared_b2(data,f,weighting="signal",rebalance_every=1,trace=True)
    f.iloc[5:]=12345
    data.beta[6:]=999
    data.book.ret[6:]=.15
    b=simulate_prepared_b2(data,f,weighting="signal",rebalance_every=1,trace=True)
    assert a["positions"][:6]==b["positions"][:6]


def test_partial_infeasibility_never_trades_frozen_or_exceeds_free_budget():
    pos=np.array([.85,.1,-.1]);nav=1.
    frozen=np.array([True,False,False]);eligible=~frozen
    new,cash,paid,traded=fund_partial(pos,nav,np.array([0.,.4,-.4]),.0003,frozen,eligible,np.ones(3))
    assert new[0]==pos[0]
    after=nav-paid
    assert np.abs(new[1:]).sum()<=max(0.,after-abs(new[0]))+1e-10
    assert abs(new.sum())>.5  # neutrality is physically impossible here
    assert cash+new.sum()==pytest.approx(after)
    assert paid==pytest.approx(.0003*np.abs(new-pos).sum())


def test_random_partial_fee_and_limits():
    rng=np.random.default_rng(812)
    for _ in range(50):
        pos=rng.uniform(-.15,.15,10);frozen=rng.random(10)<.25
        beta=rng.uniform(.5,1.5,10)
        target,_,_=signal_weights(set(range(10)),rng.normal(size=10),beta,10)
        new,cash,paid,traded=fund_partial(pos,1.,target,.003,frozen,~frozen,beta)
        np.testing.assert_array_equal(new[frozen],pos[frozen])
        assert np.abs(new[~frozen]).max(initial=0)<=.2*(1-paid)+1e-9
        assert np.abs(new).sum()<=max(1-paid,np.abs(pos[frozen]).sum())+1e-9
        assert cash+new.sum()==pytest.approx(1-paid)


def test_blend_preserves_amplitude_and_fixed_missing_component_weight():
    f=pd.DataFrame([[1.,2.,10.]])
    component=signal_component(f)
    assert component.iloc[0,2]-component.iloc[0,1]>component.iloc[0,1]-component.iloc[0,0]
    half=ensemble_blend([f,f*np.nan],mode="signal")
    np.testing.assert_allclose(half,component/2)
    np.testing.assert_allclose(ensemble_blend([f],mode="rank"),f.rank(axis=1,pct=True))


def test_fresh_attempt_quota_no_parent_context_and_no_lineage(monkeypatch,tmp_path):
    from alpha_pipeline.mechanism_evolution import MechanismMutationOperator, MECHANISMS
    from gigaevo.evolution.mutation.role_operator import RoleAwareLLMMutationOperator
    from gigaevo.evolution.mutation.base import MutationSpec
    from gigaevo.programs.program import Program
    calls=[]
    class Agent:
        async def arun(self,**kwargs):
            calls.append(kwargs)
            return {"code":"def entrypoint(panel):\n    return panel","model_used":"same-flash"}
    async def normal(self,parents,memory_instructions=None):
        return MutationSpec(code="def entrypoint(panel):\n    return panel",parents=parents,name="normal")
    monkeypatch.setattr(RoleAwareLLMMutationOperator,"mutate_single",normal)
    op=MechanismMutationOperator.__new__(MechanismMutationOperator)
    op.fresh_every=4;op.attempt=0;op.attempt_ledger=tmp_path/"attempts.jsonl"
    op.fresh_agents=[Agent() for _ in MECHANISMS];op.strip_comments_and_docstrings=False
    op.llm_wrapper=SimpleNamespace(get_last_model=lambda:"same-flash")
    parent=Program(code="SECRET_PARENT_CODE",metadata={"mutation_context":"SECRET_PARENT_METRICS"})
    async def run():
        return await asyncio.gather(*(op.mutate_single([parent]) for _ in range(16)))
    results=asyncio.run(run())
    assert sum(s.metadata["generation_kind"]=="fresh_mechanism" for s in results)==4
    assert all(x=={"input":[],"mutation_mode":"rewrite"} for x in calls)
    for spec in results[3::4]:
        child=Program.from_mutation_spec(spec)
        assert not child.lineage.parents
        assert child.metadata["memory_used"] is False
    events=[json.loads(x) for x in op.attempt_ledger.read_text().splitlines()]
    assert len(events)==32


def test_parent_distance_ignores_test_metrics():
    from alpha_pipeline.mechanism_evolution import parent_distance
    from gigaevo.programs.program import Program
    a=Program(code="x=RANK(close)",metrics={"ic_decay_horizon":.1,"test_pnl":999})
    b=Program(code="x=STD(volume)",metrics={"ic_decay_horizon":.8,"test_pnl":-999})
    d=parent_distance(a,b)
    a.metrics["test_pnl"]=-123456
    assert parent_distance(a,b)==d

def test_legacy_block_policy_does_not_rebalance_on_resume_without_membership_change():
    data,f=fixture()
    data.book.tradeable[2,0]=False
    data.book.ret[2,1]=.2
    r=simulate_prepared_b2(data,f,[("x",np.arange(1,5))],suspension_policy="block",
                           rebalance_every=1,trace=True)
    assert r["metrics"]["n_rebalances"]==1
    assert all(t["time"]==data.book.dates[1] for t in r["trades"])

@pytest.mark.parametrize("mode",["membership","signal"])
def test_frozen_contract_and_all_execution_routes(tmp_path,monkeypatch,mode):
    import hashlib,importlib.util
    from pathlib import Path
    from tests.test_intraday_study import register
    from foundation.portfolio_evaluation import execution_parameters
    from foundation.quality_monitor import configured_blend_mode
    m=register(tmp_path,monkeypatch);m.pop("sha256")
    m["execution"].update(weighting=mode,suspension_policy="partial")
    m["ensemble_blend"]="signal" if mode=="signal" else "rank"
    m["sha256"]=hashlib.sha256(json.dumps(m,sort_keys=True).encode()).hexdigest()
    (tmp_path/"manifest.json").write_text(json.dumps(m))
    assert execution_parameters()["weighting"]==mode
    assert configured_blend_mode()==m["ensemble_blend"]
    root=Path(__file__).resolve().parents[1]
    spec=importlib.util.spec_from_file_location("value_builder",root/"scripts/build_run_contract.py")
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    out=tmp_path/"contract"
    module.build_contract(fitness="f2_ic",pool="alpha_448_hourly",out=out,
                          src=module.DEFAULT_SRC,contour="intraday_hour",fitness_book="b2")
    text=(out/"task_description.txt").read_text()
    assert "Other available" in text and "every 2 trading bars" in text
    assert ("SIGNAL MAGNITUDE ALLOCATION" in text)==(mode=="signal")
    for prohibited in ["2023","2024","2025","test_start","selection_stress_fee"]:
        assert prohibited not in text


def test_frozen_beta_missing_is_disclosed_and_execution_continues():
    data,f=fixture()
    data.book.tradeable[2:4,0]=False
    data.beta[2:4,0]=np.nan
    f.iloc[1:]=f.iloc[1:].to_numpy()[:,::-1]
    r=simulate_prepared_b2(data,f,[("x",np.arange(1,5))],n_drop=3,rebalance_every=1,trace=True)
    assert r["metrics"]["stale_frozen_beta"]==2
    assert r["metrics"]["unknown_frozen_beta"]==0
    assert r["metrics"]["partial_neutrality_residual_max"]<1e-6


def test_fresh_failure_consumes_reserved_attempt_and_is_logged(monkeypatch,tmp_path):
    from alpha_pipeline.mechanism_evolution import MechanismMutationOperator,MECHANISMS
    class Empty:
        async def arun(self,**kwargs):return {"code":""}
    op=MechanismMutationOperator.__new__(MechanismMutationOperator)
    op.attempt=3;op.fresh_every=4;op.attempt_ledger=tmp_path/"ledger"
    op.fresh_agents=[Empty() for _ in MECHANISMS]
    with pytest.raises(Exception,match="no code"):
        asyncio.run(op.mutate_single([]))
    rows=[json.loads(x) for x in op.attempt_ledger.read_text().splitlines()]
    assert op.attempt==4
    assert rows[-1]["event"]=="failed" and rows[-1]["generation_kind"]=="fresh_mechanism"

def test_engine_does_not_link_fresh_child_to_unused_parent_or_memory():
    from gigaevo.evolution.engine.mutation import generate_mutations
    from gigaevo.evolution.mutation.base import MutationSpec
    from gigaevo.evolution.mutation.constants import MUTATION_MEMORY_SELECTED_IDS_METADATA_KEY
    from gigaevo.programs.program import Program
    parent=Program(code="old",metadata={MUTATION_MEMORY_SELECTED_IDS_METADATA_KEY:["old-insight"]})
    saved=[];updated=[]
    class Mutator:
        async def mutate_single(self,parents):
            return MutationSpec(code="new",parents=[],name="independent",
                                metadata={"generation_kind":"fresh_mechanism"})
    class Storage:
        async def add(self,p):saved.append(p)
        async def get(self,id):return parent
    class State:
        async def update_program(self,p):updated.append(p)
    class Selector:
        def create_parent_iterator(self,parents):yield parents
    ids=asyncio.run(generate_mutations([parent],mutator=Mutator(),storage=Storage(),
                   state_manager=State(),parent_selector=Selector(),limit=1,iteration=7))
    assert len(ids)==1 and len(saved)==1
    assert not saved[0].lineage.parents and saved[0].metadata["memory_used"] is False
    assert saved[0].metadata["iteration"]==7
    assert not updated and parent.lineage.child_count==0
