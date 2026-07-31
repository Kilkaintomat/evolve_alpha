# ts_alpha v4: target x feature representation


## slice: full

```
               acc_long_med  acc_short_med  sharpe_raw_med  net_pnl_med  sharpe_raw>0  fdr_long  fdr_short   n
target feat                                                                                                   
abs    csrank         0.493          0.504          -0.030       -0.206         0.464         0          0  69
       market         0.490          0.497          -0.028       -0.396         0.478         2          2  69
       raw            0.494          0.506           0.109        0.021         0.696         1          0  69
       tsnorm         0.496          0.501          -0.039       -0.212         0.420         1          0  69
resid  csrank         0.475          0.527          -0.166       -0.409         0.275         4         10  69
       market         0.476          0.523          -0.131       -0.426         0.333        14          9  69
       raw            0.475          0.517          -0.102       -0.242         0.362         6          0  69
       tsnorm         0.479          0.526          -0.081       -0.287         0.377         5          6  69
```


## slice: val

```
               acc_long_med  acc_short_med  sharpe_raw_med  net_pnl_med  sharpe_raw>0  fdr_long  fdr_short   n
target feat                                                                                                   
abs    csrank         0.490          0.509          -0.060        0.000         0.391         0          0  69
       market         0.487          0.500          -0.085       -0.054         0.391         0          0  69
       raw            0.480          0.493          -0.434       -0.111         0.232         0          0  69
       tsnorm         0.483          0.500          -0.264       -0.074         0.290         0          0  69
resid  csrank         0.481          0.545          -0.187       -0.005         0.304         1          0  69
       market         0.467          0.526          -0.299       -0.081         0.391         2          0  69
       raw            0.467          0.527          -0.144       -0.035         0.261         1          0  69
       tsnorm         0.477          0.541          -0.371       -0.012         0.304         1          0  69
```


## slice: test

```
               acc_long_med  acc_short_med  sharpe_raw_med  net_pnl_med  sharpe_raw>0  fdr_long  fdr_short   n
target feat                                                                                                   
abs    csrank         0.479          0.543          -0.185        0.000         0.333         0          0  69
       market         0.467          0.530          -0.243       -0.027         0.406         0          0  69
       raw            0.467          0.549           0.175        0.000         0.435         0          0  69
       tsnorm         0.475          0.543           0.159        0.000         0.420         1          0  69
resid  csrank         0.462          0.535          -0.176       -0.007         0.290         0          0  69
       market         0.465          0.538          -0.086       -0.039         0.420         1          1  69
       raw            0.468          0.523          -0.068        0.000         0.377         0          0  69
       tsnorm         0.463          0.537          -0.023        0.000         0.362         0          0  69
```
