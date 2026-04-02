from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class MatchRecord:
    match_id: int
    winner: str
    team1_players: tuple[str, ...]
    team2_players: tuple[str, ...]

    @property
    def all_players(self) -> tuple[str, ...]:
        return self.team1_players + self.team2_players


@dataclass(frozen=True, slots=True)
class LobbyPlayer:
    name: str
    preferences: tuple[int, ...]
    mmr: float | None = None
    rating_key: str | None = None


@dataclass(frozen=True, slots=True)
class AssignedPlayer:
    name: str
    rating: float
    position: int
    preference_cost: int


@dataclass(frozen=True, slots=True)
class TeamAssignment:
    name: str
    players: tuple[AssignedPlayer, ...]
    average_rating: float
    position_penalty: int


@dataclass(frozen=True, slots=True)
class BalanceResult:
    score: float
    elo_diff: float
    position_penalty: int
    team1: TeamAssignment
    team2: TeamAssignment
