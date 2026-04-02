from __future__ import annotations

from collections.abc import Mapping, Sequence

from .models import MatchRecord

DEFAULT_INITIAL_MMR = 1000.0


def expected_score(self_rating: float, opponent_average: float) -> float:
    return 1.0 / (1.0 + 10 ** ((opponent_average - self_rating) / 400.0))


def compute_ratings(
    matches: Sequence[MatchRecord],
    seed_mmrs: Mapping[str, float] | None = None,
    k_factor: float = 32.0,
    default_initial_mmr: float = DEFAULT_INITIAL_MMR,
) -> dict[str, float]:
    if k_factor <= 0:
        raise ValueError("k-factor must be greater than 0.")
    if default_initial_mmr <= 0:
        raise ValueError("default initial MMR must be greater than 0.")

    ratings = {
        name: default_initial_mmr for name in (seed_mmrs or {})
    }

    for match in matches:
        for player in match.all_players:
            ratings.setdefault(player, default_initial_mmr)

        snapshot = {player: ratings[player] for player in match.all_players}
        team1_average = sum(snapshot[player] for player in match.team1_players) / 5.0
        team2_average = sum(snapshot[player] for player in match.team2_players) / 5.0

        team1_result = 1.0 if match.winner == "team1" else 0.0
        team2_result = 1.0 - team1_result

        for player in match.team1_players:
            expectation = expected_score(snapshot[player], team2_average)
            ratings[player] = snapshot[player] + k_factor * (team1_result - expectation)

        for player in match.team2_players:
            expectation = expected_score(snapshot[player], team1_average)
            ratings[player] = snapshot[player] + k_factor * (team2_result - expectation)

    return ratings


def sorted_ratings(ratings: Mapping[str, float]) -> list[tuple[str, float]]:
    return sorted(ratings.items(), key=lambda item: (-item[1], item[0]))
