from __future__ import annotations

import pytest

from inhouse.csv_io import parse_matches


def test_parse_matches_sorts_rows_by_match_id(tmp_path):
    csv_path = tmp_path / "matches.csv"
    csv_path.write_text(
        "\n".join(
            [
                "match_id,winner,p1_name,p2_name,p3_name,p4_name,p5_name,p6_name,p7_name,p8_name,p9_name,p10_name",
                "1002,team2,alice,bob,charlie,dave,eve,frank,grace,heidi,ivan,judy",
                "1001,team1,alice,bob,charlie,dave,eve,frank,grace,heidi,ivan,judy",
            ]
        ),
        encoding="utf-8",
    )

    matches = parse_matches(csv_path)

    assert [match.match_id for match in matches] == [1001, 1002]
    assert matches[0].team1_players == ("alice", "bob", "charlie", "dave", "eve")
    assert matches[0].team2_players == ("frank", "grace", "heidi", "ivan", "judy")


def test_parse_matches_rejects_duplicate_names_in_a_row(tmp_path):
    csv_path = tmp_path / "matches.csv"
    csv_path.write_text(
        "\n".join(
            [
                "match_id,winner,p1_name,p2_name,p3_name,p4_name,p5_name,p6_name,p7_name,p8_name,p9_name,p10_name",
                "1001,team1,alice,alice,charlie,dave,eve,frank,grace,heidi,ivan,judy",
            ]
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="duplicate player name"):
        parse_matches(csv_path)
