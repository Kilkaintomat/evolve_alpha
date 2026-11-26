# Signal generation functions package

from .batch_analysis import (
    analyze_strategy_on_all_pairs,
    print_strategy_summary,
    plot_mean_returns,
    create_strategy_comparison_table,
    plot_strategy_comparison
)

__all__ = [
    'analyze_strategy_on_all_pairs',
    'print_strategy_summary',
    'plot_mean_returns',
    'create_strategy_comparison_table',
    'plot_strategy_comparison'
]
