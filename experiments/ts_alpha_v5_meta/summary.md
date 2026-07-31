# ts_alpha v5: мета-модель поверх книги

H=5, top10/side, композит 20 сидов, q_meta=0.5


## slice: full

```
           acc_long_med  acc_short_med  sharpe_raw_med  net_pnl_med  sharpe_raw>0  fdr_long  fdr_short  active_med   n
variant                                                                                                               
book_meta         0.508          0.544           0.102        0.014         0.638         0          0       0.337  69
book_raw          0.503          0.541           0.101        0.037         0.681         1          0       0.412  69
```


## slice: val

```
           acc_long_med  acc_short_med  sharpe_raw_med  net_pnl_med  sharpe_raw>0  fdr_long  fdr_short  active_med   n
variant                                                                                                               
book_meta         0.476          0.574           0.051        0.000         0.507         0          0       0.320  69
book_raw          0.510          0.558           0.369        0.067         0.609         3          0       0.461  69
```


## slice: test

```
           acc_long_med  acc_short_med  sharpe_raw_med  net_pnl_med  sharpe_raw>0  fdr_long  fdr_short  active_med   n
variant                                                                                                               
book_meta         0.398          0.544          -0.117          0.0         0.449         0          0       0.336  69
book_raw          0.403          0.547          -0.258          0.0         0.435         0          0       0.443  69
```
