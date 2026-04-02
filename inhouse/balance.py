from __future__ import annotations

from itertools import combinations, permutations
from pathlib import Path
import csv

from .models import AssignedPlayer, BalanceResult, LobbyPlayer, TeamAssignment
from .elo import DEFAULT_INITIAL_MMR

POSITIONS = (1, 2, 3, 4, 5)
UNRANKED_POSITION_COST = 100


def parse_player_specs(text: str) -> list[LobbyPlayer]:
    cleaned_parts: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if line:
            cleaned_parts.append(line)
    tokens = " ".join(cleaned_parts).split()

    players: list[LobbyPlayer] = []
    seen_names: set[str] = set()

    for token in tokens:
        parts = token.split(":")
        if len(parts) == 2:
            name, second_part = parts
            if "," in second_part:
                mmr_text = ""
                preferences_text = second_part
            else:
                mmr_text = second_part
                preferences_text = ""
        elif len(parts) == 3:
            name, mmr_text, preferences_text = parts
        else:
            raise ValueError(
                f"Invalid player spec {token!r}; expected name:mmr:pos1,pos2,... or name:pos1,pos2,..."
            )

        name = name.strip()
        if not name:
            raise ValueError(f"Invalid player spec {token!r}; player name is required.")
        if name in seen_names:
            raise ValueError(f"Duplicate player {name!r} in player specs.")

        mmr = _parse_mmr(name, mmr_text)

        preferences = _parse_preferences(name, preferences_text)
        players.append(LobbyPlayer(name=name, preferences=preferences, mmr=mmr))
        seen_names.add(name)

    return players


def load_player_specs(path: str | Path) -> list[LobbyPlayer]:
    text = Path(path).read_text(encoding="utf-8")
    return parse_player_specs(text)


def build_seed_mmrs(players: list[LobbyPlayer]) -> dict[str, float]:
    return {
        player.rating_key or player.name: DEFAULT_INITIAL_MMR
        for player in players
    }


def load_player_aliases(path: str | Path) -> dict[str, str]:
    alias_map: dict[str, str] = {}
    with Path(path).open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        required_columns = {"player_name", "player_id"}
        if reader.fieldnames is None or set(reader.fieldnames) != required_columns:
            raise ValueError("player_ids.csv must contain player_name,player_id columns.")

        for row in reader:
            player_name = (row["player_name"] or "").strip()
            player_id = (row["player_id"] or "").strip()
            if not player_name or not player_id:
                continue
            alias_map[player_name.casefold()] = player_id
            alias_map[player_id.casefold()] = player_id

    return alias_map


def resolve_player_aliases(
    players: list[LobbyPlayer],
    alias_map: dict[str, str],
) -> list[LobbyPlayer]:
    resolved_players: list[LobbyPlayer] = []
    for player in players:
        rating_key = alias_map.get(player.name.casefold(), player.name)
        resolved_players.append(
            LobbyPlayer(
                name=player.name,
                preferences=player.preferences,
                mmr=player.mmr,
                rating_key=rating_key,
            )
        )
    return resolved_players


def position_cost(player: LobbyPlayer, position: int) -> int:
    try:
        return player.preferences.index(position)
    except ValueError:
        return UNRANKED_POSITION_COST


def best_team_assignment(
    team_name: str,
    players: tuple[LobbyPlayer, ...],
    ratings: dict[str, float],
) -> TeamAssignment:
    best_cost: int | None = None
    best_positions: tuple[int, ...] | None = None

    for positions in permutations(POSITIONS):
        total_cost = sum(
            position_cost(player, position)
            for player, position in zip(players, positions, strict=True)
        )
        if best_cost is None or total_cost < best_cost or (
            total_cost == best_cost and positions < best_positions
        ):
            best_cost = total_cost
            best_positions = positions

    assert best_cost is not None
    assert best_positions is not None

    assigned_players = [
        AssignedPlayer(
            name=player.name,
            rating=ratings[player.rating_key or player.name],
            position=position,
            preference_cost=position_cost(player, position),
        )
        for player, position in zip(players, best_positions, strict=True)
    ]
    assigned_players.sort(key=lambda assigned: assigned.position)

    return TeamAssignment(
        name=team_name,
        players=tuple(assigned_players),
        average_rating=sum(ratings[player.rating_key or player.name] for player in players) / 5.0,
        position_penalty=best_cost,
    )


def find_best_balances(
    players: list[LobbyPlayer],
    ratings: dict[str, float],
    *,
    elo_weight: float = 1.0,
    pos_weight: float = 50.0,
    top_n: int = 1,
) -> list[BalanceResult]:
    if len(players) != 10:
        raise ValueError("Balance requires exactly 10 players.")
    if len({player.name for player in players}) != 10:
        raise ValueError("Balance requires 10 unique player names.")
    if top_n <= 0:
        raise ValueError("--top must be greater than 0.")
    if elo_weight < 0 or pos_weight < 0:
        raise ValueError("Weights must be non-negative.")

    missing_ratings = [
        player.name
        for player in players
        if (player.rating_key or player.name) not in ratings
    ]
    if missing_ratings:
        formatted = ", ".join(sorted(missing_ratings))
        raise ValueError(f"Missing rating for player(s): {formatted}.")

    balance_results: list[BalanceResult] = []
    anchored_player = players[0]

    for extra_team1_players in combinations(players[1:], 4):
        team1_players = (anchored_player, *extra_team1_players)
        team1_names = {player.name for player in team1_players}
        team2_players = tuple(player for player in players if player.name not in team1_names)

        team1_assignment = best_team_assignment("Team 1", team1_players, ratings)
        team2_assignment = best_team_assignment("Team 2", team2_players, ratings)

        elo_diff = abs(team1_assignment.average_rating - team2_assignment.average_rating)
        position_penalty = (
            team1_assignment.position_penalty + team2_assignment.position_penalty
        )
        score = elo_diff * elo_weight + position_penalty * pos_weight

        balance_results.append(
            BalanceResult(
                score=score,
                elo_diff=elo_diff,
                position_penalty=position_penalty,
                team1=team1_assignment,
                team2=team2_assignment,
            )
        )

    balance_results.sort(key=_result_sort_key)
    return balance_results[:top_n]


def format_balance_result(result: BalanceResult) -> str:
    lines = [
        (
            f"Score: {result.score:.2f} | "
            f"Rating diff: {result.elo_diff:.2f} | "
            f"Position penalty: {result.position_penalty}"
        ),
        _format_team(result.team1),
        _format_team(result.team2),
    ]
    return "\n".join(lines)


def _parse_preferences(name: str, text: str) -> tuple[int, ...]:
    if not text:
        return ()

    preferences: list[int] = []
    seen_positions: set[int] = set()
    for raw_position in text.split(","):
        position_text = raw_position.strip()
        if not position_text:
            raise ValueError(f"Empty position entry for player {name!r}.")
        try:
            position = int(position_text)
        except ValueError as exc:
            raise ValueError(
                f"Invalid position {position_text!r} for player {name!r}."
            ) from exc
        if position not in POSITIONS:
            raise ValueError(
                f"Position must be 1-5 for player {name!r}, got {position}."
            )
        if position in seen_positions:
            raise ValueError(f"Duplicate position {position} for player {name!r}.")
        preferences.append(position)
        seen_positions.add(position)

    return tuple(preferences)


def _parse_mmr(name: str, text: str) -> float | None:
    cleaned = text.strip()
    if not cleaned:
        return None

    try:
        mmr = float(cleaned)
    except ValueError as exc:
        raise ValueError(f"Invalid MMR {text!r} for player {name!r}.") from exc
    if mmr <= 0:
        raise ValueError(f"MMR must be greater than 0 for player {name!r}.")
    return mmr


def _format_team(team: TeamAssignment) -> str:
    lines = [
        (
            f"{team.name} | Avg rating: {team.average_rating:.2f} | "
            f"Position penalty: {team.position_penalty}"
        )
    ]
    for player in team.players:
        lines.append(
            (
                f"  Pos {player.position}: {player.name} | "
                f"Rating {player.rating:.2f} | "
                f"Pref cost {player.preference_cost}"
            )
        )
    return "\n".join(lines)


def _result_sort_key(result: BalanceResult) -> tuple[object, ...]:
    return (
        round(result.score, 8),
        round(result.elo_diff, 8),
        result.position_penalty,
        tuple((player.name, player.position) for player in result.team1.players),
        tuple((player.name, player.position) for player in result.team2.players),
    )
