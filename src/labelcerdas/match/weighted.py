"""OCR-confusion-weighted edit distance (PRD FR-MATCH-05, Appendix C)."""

from __future__ import annotations

_SUB_PAIRS: frozenset[frozenset[str]] = frozenset(
    frozenset(p)
    for p in [
        ("o", "0"),
        ("o", "u"),
        ("c", "e"),
        ("i", "l"),
        ("i", "1"),
        ("l", "1"),
        ("s", "5"),
        ("b", "8"),
        ("g", "9"),
        ("z", "2"),
        ("n", "u"),
        ("h", "b"),
        ("a", "o"),
    ]
)
_MULTI: tuple[tuple[str, str], ...] = (("rn", "m"), ("cl", "d"), ("vv", "w"))

SUB_COST = 0.5
EDIT_COST = 1.0


def _sub_cost(x: str, y: str) -> float:
    if x == y:
        return 0.0
    return SUB_COST if frozenset((x, y)) in _SUB_PAIRS else EDIT_COST


def weighted_distance(a: str, b: str) -> float:
    n, m = len(a), len(b)
    inf = float("inf")
    dp = [[inf] * (m + 1) for _ in range(n + 1)]
    dp[0][0] = 0.0
    for i in range(n + 1):
        for j in range(m + 1):
            cur = dp[i][j]
            if cur == inf:
                continue
            if i < n:
                dp[i + 1][j] = min(dp[i + 1][j], cur + EDIT_COST)
            if j < m:
                dp[i][j + 1] = min(dp[i][j + 1], cur + EDIT_COST)
            if i < n and j < m:
                dp[i + 1][j + 1] = min(dp[i + 1][j + 1], cur + _sub_cost(a[i], b[j]))
            for two, one in _MULTI:
                if i + 2 <= n and j < m and a[i : i + 2] == two and b[j] == one:
                    dp[i + 2][j + 1] = min(dp[i + 2][j + 1], cur + SUB_COST)
                if i < n and j + 2 <= m and a[i] == one and b[j : j + 2] == two:
                    dp[i + 1][j + 2] = min(dp[i + 1][j + 2], cur + SUB_COST)
    return dp[n][m]


def weighted_similarity(a: str, b: str) -> float:
    longest = max(len(a), len(b))
    if longest == 0:
        return 1.0
    return 1.0 - weighted_distance(a, b) / longest
