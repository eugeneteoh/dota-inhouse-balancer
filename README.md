# Dota Inhouse Balancer

`inhouse` is a small CLI that:

- replays inhouse match history from CSV
- applies Elo-style inhouse adjustments
- starts unseen players at `1000`
- balances a 10-player lobby across two teams while respecting role preferences

## Match CSV

```csv
match_id,winner,p1_name,p2_name,p3_name,p4_name,p5_name,p6_name,p7_name,p8_name,p9_name,p10_name
1001,team1,alice,bob,charlie,dave,eve,frank,grace,heidi,ivan,judy
```

`p1_name` through `p5_name` are team 1. `p6_name` through `p10_name` are team 2. Player order inside a team has no positional meaning.

## Player Specs

Player specs are whitespace-separated:

```text
alice:2,1,3 bob:1,2 frank:5,4
```

Format: `name:pos1,pos2,...`

The parser still accepts `name:mmr:pos1,pos2,...`, but MMR is ignored.

Positions are only used by the `balance` command.

## Usage

```bash
uv run inhouse ratings sample_matches.csv
uv run inhouse balance sample_matches.csv --players "alice:2,1,3 bob:1,2 charlie:3 dave:4 eve:5 frank:1 grace:2 heidi:3 ivan:4 judy:5"
uv run pytest
```
