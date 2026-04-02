from __future__ import annotations

import pytest

from inhouse.elo import compute_ratings
from inhouse.models import MatchRecord


def test_compute_ratings_starts_unseen_players_at_1000():
    match = MatchRecord(
        match_id=1001,
        winner="team1",
        team1_players=("alice", "bob", "charlie", "dave", "eve"),
        team2_players=("frank", "grace", "heidi", "ivan", "judy"),
    )

    ratings = compute_ratings([match])

    assert ratings["alice"] == pytest.approx(1016.0)
    assert ratings["judy"] == pytest.approx(984.0)


def test_compute_ratings_ignores_supplied_seed_mmr_values():
    match = MatchRecord(
        match_id=1001,
        winner="team1",
        team1_players=("alice", "bob", "charlie", "dave", "eve"),
        team2_players=("frank", "grace", "heidi", "ivan", "judy"),
    )
    seeds = {
        "alice": 9999,
        "bob": 200,
    }

    ratings = compute_ratings([match], seeds)

    assert ratings["alice"] == pytest.approx(1016.0)
    assert ratings["bob"] == pytest.approx(1016.0)
