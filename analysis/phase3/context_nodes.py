"""Rebuild 29-day profiles for all neighbor nodes, including day-inactive accounts."""

from concurrent.futures import ProcessPoolExecutor

from analysis.phase3.common import TRAIN, VAL
from analysis.phase3.context_features import node_profiles

if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=2) as pool:
        list(pool.map(node_profiles, TRAIN + VAL))
