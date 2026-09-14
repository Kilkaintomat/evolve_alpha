"""Paired session bootstrap against frozen seed controls; descriptive, no selection."""
from pathlib import Path
import argparse
import pandas as pd
from audit_hourly_factors import read, save
from audit_hourly_attribution import bootstrap_sessions


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--audit',type=Path,required=True)
    root=parser.parse_args().audit
    protocol=read(root/'audit_input.json');comparison=read(root/'analysis/comparison.json')
    output=[]
    def daily(name, column='net'):
        net=pd.read_csv(root/'analysis/arms'/name/'curves.csv',index_col=0,parse_dates=True)[column]
        net=net.loc[(net.index>='2023-01-01')&(net.index<'2025-01-01')]
        return (1+net).groupby(net.index.normalize()).prod()-1
    for name,arm in protocol['scenarios'].items():
        if comparison[name]['status']=='unavailable':continue
        family=f'{arm["book"]}_{arm["manifest"]["horizon_bars"]}'
        for suffix in ('seed_top32','seed_pool'):
            control=f'{family}_{suffix}'
            if comparison[control]['status']=='unavailable':continue
            pair=pd.concat([daily(name, 'centered_net'),daily(control)],axis=1,keys=['evolved','seed']).dropna()
            difference=pair['evolved']-pair['seed']
            output.append(dict(portfolio=name,control=control,control_status=comparison[control]['status'],
                               blend='centered for both portfolios; retrospective diagnostic',
                               annual_mean_difference=float(difference.mean()*252),
                               bootstrap=bootstrap_sessions(difference,replicas=protocol['bootstrap_replicates'])))
    save(root/'analysis/paired_controls.json',output)


if __name__=='__main__':main()
