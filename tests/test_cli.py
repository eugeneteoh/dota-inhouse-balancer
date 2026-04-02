from __future__ import annotations

from pathlib import Path

from inhouse.cli import main


PLAYER_SPECS = (
    "alice:2,1,3 bob:1,2 charlie:3 dave:4 eve:5 "
    "frank:1 grace:2 heidi:3 ivan:4 judy:5"
)


def test_ratings_command_prints_leaderboard(capsys):
    exit_code = main(["ratings", "sample_matches.csv"])

    captured = capsys.readouterr()

    assert exit_code == 0
    assert "alice:" in captured.out
    assert "judy:" in captured.out


def test_balance_command_prints_balanced_teams(capsys):
    exit_code = main(
        [
            "balance",
            "sample_matches.csv",
            "--players",
            PLAYER_SPECS,
            "--top",
            "2",
        ]
    )

    captured = capsys.readouterr()

    assert exit_code == 0
    assert "Candidate 1" in captured.out
    assert "Team 1" in captured.out
    assert "Team 2" in captured.out


def test_balance_command_accepts_history_only_lobby_file(tmp_path, capsys):
    player_file = tmp_path / "players.txt"
    player_file.write_text(
        "\n".join(
            [
                "alice:1,2,3,4,5",
                "bob:1,2,3,4,5",
                "charlie:1,2,3,4,5",
                "dave:1,2,3,4,5",
                "eve:1,2,3,4,5",
                "frank:1,2,3,4,5",
                "grace:1,2,3,4,5",
                "heidi:1,2,3,4,5",
                "ivan:1,2,3,4,5",
                "judy:1,2,3,4,5",
            ]
        ),
        encoding="utf-8",
    )

    exit_code = main(
        [
            "balance",
            "sample_matches.csv",
            "--players-file",
            str(player_file),
        ]
    )

    captured = capsys.readouterr()

    assert exit_code == 0
    assert "Score:" in captured.out


def test_balance_command_rejects_non_ten_player_lobbies(tmp_path, capsys):
    player_file = tmp_path / "players.txt"
    player_file.write_text(
        "\n".join(
            [
                "alice:5400:2,1,3",
                "bob:1,2",
                "charlie:3",
                "dave:4",
                "eve:5",
                "frank:1",
                "grace:2",
                "heidi:3",
                "ivan:4",
            ]
        ),
        encoding="utf-8",
    )

    exit_code = main(
        [
            "balance",
            str(Path("sample_matches.csv")),
            "--players-file",
            str(player_file),
        ]
    )

    captured = capsys.readouterr()

    assert exit_code == 2
    assert "exactly 10 players" in captured.err
