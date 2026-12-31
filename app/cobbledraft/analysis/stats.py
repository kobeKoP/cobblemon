"""Statistics used to make claims with known uncertainty."""
from __future__ import annotations

import math
from math import comb

import numpy as np
from scipy.optimize import linprog


def wilson(wins: float, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for a win rate."""
    if n == 0:
        return (0.0, 1.0)
    p = wins / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def best_of(p: float, n: int = 5) -> float:
    """P(win a best-of-n) given independent game win probability p."""
    need = n // 2 + 1
    return sum(comb(need - 1 + k, k) * p ** need * (1 - p) ** k for k in range(need))


def solve_matrix_game(payoff: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """Nash equilibrium of a zero-sum matrix game. payoff[i, j] = row player's value.
    Returns (row mixed strategy, column mixed strategy, game value)."""
    A = np.asarray(payoff, dtype=float)
    m, n = A.shape
    shift = A.min() - 1.0
    B = A - shift  # make strictly positive
    # row player: maximise v s.t. B^T x >= v  -> classic LP: min sum(u) s.t. B^T u >= 1, u>=0
    res_r = linprog(np.ones(m), A_ub=-B.T, b_ub=-np.ones(n), bounds=[(0, None)] * m, method="highs")
    res_c = linprog(-np.ones(n), A_ub=B, b_ub=np.ones(m), bounds=[(0, None)] * n, method="highs")
    x = res_r.x / res_r.x.sum()
    y = res_c.x / res_c.x.sum()
    value = 1.0 / res_r.x.sum() + shift
    return x, y, value


def bradley_terry(wins: np.ndarray, iters: int = 200) -> np.ndarray:
    """Bradley-Terry strengths from a pairwise wins matrix wins[i, j] = times i beat j.
    Returns log-strengths centred on 0 (Elo-like scale: multiply by 400/ln(10))."""
    k = wins.shape[0]
    p = np.ones(k)
    games = wins + wins.T
    total_wins = wins.sum(axis=1)
    for _ in range(iters):
        denom = np.array([sum(games[i, j] / (p[i] + p[j]) for j in range(k) if j != i and games[i, j] > 0) for i in range(k)])
        p_new = np.where(denom > 0, (total_wins + 0.5) / np.maximum(denom, 1e-12), p)
        p_new /= np.exp(np.log(p_new).mean())
        if np.allclose(p_new, p, rtol=1e-8):
            break
        p = p_new
    return np.log(p)


def games_needed(delta: float, p: float = 0.5, z: float = 1.96) -> int:
    """Games per arm to detect a win-rate difference `delta` (two-sided, ~80% power)."""
    zb = 0.84
    return math.ceil(((z + zb) ** 2 * 2 * p * (1 - p)) / (delta ** 2))
