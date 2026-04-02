from __future__ import annotations

import pytest

from inhouse.balance import best_team_assignment, find_best_balances, parse_player_specs
from inhouse.balance import resolve_player_aliases


def test_parse_player_specs_reads_mmr_and_ordered_preferences():
    players = parse_player_specs("alice:5400:2,1,3 bob:5100:1,2")

    assert players[0].name == "alice"
    assert players[0].mmr == pytest.approx(5400)
    assert players[0].preferences == (2, 1, 3)


def test_parse_player_specs_accepts_preferences_without_mmr():
    players = parse_player_specs("Ehui:3,4,5,2,1")

    assert players[0].name == "Ehui"
    assert players[0].mmr is None
    assert players[0].preferences == (3, 4, 5, 2, 1)


def test_best_team_assignment_minimizes_total_preference_penalty():
    players = parse_player_specs(
        "alice:5000:1 bob:5000:2 charlie:5000:3 dave:5000:4 eve:5000:5"
    )
    ratings = {player.name: player.mmr for player in players}

    assignment = best_team_assignment("Team 1", tuple(players), ratings)

    assert assignment.position_penalty == 0
    assert [player.position for player in assignment.players] == [1, 2, 3, 4, 5]


def test_find_best_balances_returns_requested_number_of_ranked_candidates():
    players = parse_player_specs(
        "alice:5400:1 bob:5300:2 charlie:5200:3 dave:5100:4 eve:5000:5 "
        "frank:4900:1 grace:4800:2 heidi:4700:3 ivan:4600:4 judy:4500:5"
    )
    ratings = {player.name: player.mmr for player in players}

    results = find_best_balances(players, ratings, top_n=3)

    assert len(results) == 3
    assert results[0].score <= results[1].score <= results[2].score
    assert results[0].elo_diff <= results[2].elo_diff


def test_find_best_balances_requires_exactly_ten_players():
    players = parse_player_specs(
        "alice:5400:1 bob:5300:2 charlie:5200:3 dave:5100:4 eve:5000:5 "
        "frank:4900:1 grace:4800:2 heidi:4700:3 ivan:4600:4"
    )
    ratings = {player.name: player.mmr for player in players}

    with pytest.raises(ValueError, match="exactly 10 players"):
        find_best_balances(players, ratings)


def test_resolve_player_aliases_uses_history_ids_for_known_names():
    players = parse_player_specs("Ehui:3,4,5,2,1 By:5,4,3,2,1 DDC:3,2,1,4,5")

    resolved = resolve_player_aliases(
        players,
        {
            "ehui": "EH",
            "by": "BY",
            "ddc": "DDC",
        },
    )

    assert [player.rating_key for player in resolved] == ["EH", "BY", "DDC"]
