# ts_alpha model x window bench (mode A)


## slice: full

```
                 acc_long_med  acc_short_med  share_acc_long>50  sharpe_raw_med  net_pnl_med  sharpe_raw>0  fdr_long  fdr_short   n
model window                                                                                                                       
lgbm  expanding         0.486          0.502              0.246          -0.102       -0.366         0.319         0          1  69
      w1008             0.487          0.498              0.203          -0.102       -0.454         0.348         0          1  69
      w252              0.493          0.497              0.420          -0.080       -0.332         0.420         0          1  69
      w504              0.488          0.500              0.261          -0.099       -0.316         0.362         0          1  69
      w756              0.488          0.498              0.290          -0.099       -0.337         0.362         0          0  69
```


## slice: val

```
                 acc_long_med  acc_short_med  share_acc_long>50  sharpe_raw_med  net_pnl_med  sharpe_raw>0  fdr_long  fdr_short   n
model window                                                                                                                       
lgbm  expanding         0.495          0.511              0.348          -0.014       -0.005         0.420         0          0  69
      w1008             0.480          0.511              0.290          -0.197       -0.033         0.333         1          0  69
      w252              0.487          0.494              0.275          -0.240       -0.047         0.246         0          0  69
      w504              0.488          0.497              0.261          -0.278       -0.013         0.333         0          0  69
      w756              0.481          0.505              0.275          -0.172       -0.002         0.333         1          1  69
```


## slice: test

```
                 acc_long_med  acc_short_med  share_acc_long>50  sharpe_raw_med  net_pnl_med  sharpe_raw>0  fdr_long  fdr_short   n
model window                                                                                                                       
lgbm  expanding         0.462          0.529              0.174          -0.314       -0.013         0.348         0          1  69
      w1008             0.464          0.532              0.159          -0.197       -0.026         0.333         0          1  69
      w252              0.485          0.533              0.188           0.158        0.000         0.464         0          1  69
      w504              0.462          0.546              0.145          -0.108       -0.025         0.333         0          0  69
      w756              0.459          0.540              0.174          -0.046        0.000         0.377         0          1  69
```
