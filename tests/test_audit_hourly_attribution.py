"""Check the resampling law and distinguish duplicate from independent signals."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from audit_hourly_attribution import stationary_indices, signal_redundancy


def test_stationary_bootstrap_has_geometric_blocks_and_circular_continuation():
    n, draws, length = 101, 5000, 20
    indices = stationary_indices(n, draws, length, np.random.default_rng(7))
    assert indices.shape == (draws, n)
    assert indices.min() == 0 and indices.max() == n-1
    continuation = indices[:, 1:] == (indices[:, :-1]+1) % n
    assert continuation.mean() == pytest.approx(1-1/length+1/(length*n), abs=.002)
    assert ((indices[:, :-1] == n-1) & (indices[:, 1:] == 0)).any()
    counts = np.bincount(indices[:, 0], minlength=n)
    assert np.max(abs(counts-draws/n)) < 4*np.sqrt(draws/n)


def test_effective_factor_count_detects_exact_duplication():
    rng = np.random.default_rng(42)
    independent = rng.normal(size=(20000, 4))
    one = signal_redundancy(np.tile(independent[:, :1], (1, 4)))
    four = signal_redundancy(independent)
    assert one['effective_factors'] == pytest.approx(1.)
    assert one['first_pc_fraction'] == pytest.approx(1.)
    assert one['signal_variance_shares'] == pytest.approx([.25]*4)
    assert four['effective_factors'] > 3.99
    assert sum(four['signal_variance_shares']) == pytest.approx(1.)
