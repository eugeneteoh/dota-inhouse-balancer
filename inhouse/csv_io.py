from __future__ import annotations

import csv
from pathlib import Path

from .models import MatchRecord

EXPECTED_COLUMNS = [
    "match_id",
    "winner",
    "p1_name",
    "p2_name",
    "p3_name",
    "p4_name",
    "p5_name",
    "p6_name",
    "p7_name",
    "p8_name",
    "p9_name",
    "p10_name",
]
VALID_WINNERS = {"team1", "team2"}


def parse_matches(path: str | Path) -> list[MatchRecord]:
    csv_path = Path(path)
    with csv_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fieldnames = [field.strip() for field in reader.fieldnames or []]
        if fieldnames != EXPECTED_COLUMNS:
            raise ValueError(
                "Match CSV header must be exactly: "
                + ", ".join(EXPECTED_COLUMNS)
            )

        matches: list[MatchRecord] = []
        for row_number, row in enumerate(reader, start=2):
            values = {
                key.strip(): (value or "").strip()
                for key, value in row.items()
                if key is not None
            }
            if not any(values.values()):
                continue

            match_id_text = values["match_id"]
            if not match_id_text:
                raise ValueError(f"Row {row_number}: missing match_id.")
            try:
                match_id = int(match_id_text)
            except ValueError as exc:
                raise ValueError(
                    f"Row {row_number}: invalid match_id {match_id_text!r}."
                ) from exc

            winner = values["winner"].lower()
            if winner not in VALID_WINNERS:
                raise ValueError(
                    f"Row {row_number}: winner must be one of "
                    f"{sorted(VALID_WINNERS)}, got {values['winner']!r}."
                )

            players = [values[f"p{index}_name"] for index in range(1, 11)]
            if any(not player for player in players):
                raise ValueError(f"Row {row_number}: each match must include 10 players.")
            if len(set(players)) != 10:
                raise ValueError(f"Row {row_number}: duplicate player name in match.")

            matches.append(
                MatchRecord(
                    match_id=match_id,
                    winner=winner,
                    team1_players=tuple(players[:5]),
                    team2_players=tuple(players[5:]),
                )
            )

    return sorted(matches, key=lambda match: match.match_id)
