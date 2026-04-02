from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from .balance import build_seed_mmrs, find_best_balances, format_balance_result
from .balance import load_player_aliases, load_player_specs, parse_player_specs
from .balance import resolve_player_aliases
from .csv_io import parse_matches
from .elo import compute_ratings, sorted_ratings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="inhouse")
    subparsers = parser.add_subparsers(dest="command", required=True)

    ratings_parser = subparsers.add_parser("ratings", help="Compute current ratings.")
    _add_common_history_args(ratings_parser)

    balance_parser = subparsers.add_parser("balance", help="Balance a 10-player lobby.")
    _add_common_history_args(balance_parser)
    _add_player_source_args(balance_parser)
    balance_parser.add_argument(
        "--elo-weight",
        type=float,
        default=1.0,
        help="Weight applied to average team rating difference.",
    )
    balance_parser.add_argument(
        "--pos-weight",
        type=float,
        default=50.0,
        help="Weight applied to total role preference penalty.",
    )
    balance_parser.add_argument(
        "--top",
        type=int,
        default=1,
        help="Show the top N balance candidates.",
    )

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "ratings":
            return _run_ratings(args)
        if args.command == "balance":
            return _run_balance(args)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(f"error: unknown command {args.command!r}", file=sys.stderr)
    return 2


def _add_common_history_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("matches_csv", type=Path, help="Path to match history CSV.")
    parser.add_argument(
        "--k-factor",
        type=float,
        default=32.0,
        help="K-factor used by the Elo update formula.",
    )


def _add_player_source_args(parser: argparse.ArgumentParser) -> None:
    player_group = parser.add_mutually_exclusive_group(required=True)
    player_group.add_argument(
        "--players",
        help="Whitespace-separated player specs: name:pos1,pos2,...",
    )
    player_group.add_argument(
        "--players-file",
        type=Path,
        help="File containing player specs.",
    )


def _run_ratings(args: argparse.Namespace) -> int:
    matches = parse_matches(args.matches_csv)
    ratings = compute_ratings(matches, k_factor=args.k_factor)

    for name, rating in sorted_ratings(ratings):
        print(f"{name}: {rating:.2f}")

    return 0


def _run_balance(args: argparse.Namespace) -> int:
    players = _load_players(args, args.matches_csv)
    if len(players) != 10:
        raise ValueError("Balance requires exactly 10 players.")

    matches = parse_matches(args.matches_csv)
    ratings = compute_ratings(matches, build_seed_mmrs(players), k_factor=args.k_factor)
    results = find_best_balances(
        players,
        ratings,
        elo_weight=args.elo_weight,
        pos_weight=args.pos_weight,
        top_n=args.top,
    )

    for index, result in enumerate(results, start=1):
        if len(results) > 1:
            print(f"Candidate {index}")
        print(format_balance_result(result))
        if index != len(results):
            print()

    return 0


def _load_players(args: argparse.Namespace, matches_csv: Path):
    if args.players is not None:
        players = parse_player_specs(args.players)
    elif args.players_file is not None:
        players = load_player_specs(args.players_file)
    else:
        raise ValueError("Either --players or --players-file is required.")

    if not players:
        raise ValueError("At least one player spec is required.")
    alias_map = _load_alias_map(matches_csv)
    return resolve_player_aliases(players, alias_map)


def _load_alias_map(matches_csv: Path) -> dict[str, str]:
    candidate_paths = [
        Path.cwd() / "player_ids.csv",
        matches_csv.parent / "player_ids.csv",
    ]

    for candidate_path in candidate_paths:
        if candidate_path.is_file():
            return load_player_aliases(candidate_path)
    return {}
