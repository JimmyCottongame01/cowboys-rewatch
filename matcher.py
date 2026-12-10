"""Cowboys Rewatch matcher.

For every remaining Cowboys game, score each past regular-season win over the
same opponent, pick the best one, and save the results to matches.json for the
Roku channel to download.
"""
import argparse
import json
from datetime import date
from pathlib import Path

import pandas as pd

FRANCHISE = {"STL": "LA", "SD": "LAC", "OAK": "LV"}
PRIMETIME_DAYS = {"Thursday", "Sunday", "Monday"}
NAMES = {
    "ARI": "Cardinals", "ATL": "Falcons", "BAL": "Ravens", "BUF": "Bills",
    "CAR": "Panthers", "CHI": "Bears", "CIN": "Bengals", "CLE": "Browns",
    "DEN": "Broncos", "DET": "Lions", "GB": "Packers", "HOU": "Texans",
    "IND": "Colts", "JAX": "Jaguars", "KC": "Chiefs", "LA": "Rams",
    "LAC": "Chargers", "LV": "Raiders", "MIA": "Dolphins", "MIN": "Vikings",
    "NE": "Patriots", "NO": "Saints", "NYG": "Giants", "NYJ": "Jets",
    "PHI": "Eagles", "PIT": "Steelers", "SEA": "Seahawks", "SF": "49ers",
    "TB": "Buccaneers", "TEN": "Titans", "WAS": "Commanders",
}


def load_1990s():
    """1990-1998 seasons from data/games_1970-2001.csv, reshaped to match nflverse.

    This file has dates and scores but no kickoff times, so:
    Monday games are Monday Night Football (7:00 p.m. or later),
    and every other game is treated as an afternoon game.
    """
    path = Path("data/games_1970-2001.csv")
    if not path.exists():
        return pd.DataFrame()
    old = pd.read_csv(path)
    old = old[(old["season"] >= 1990) & (old["season"] <= 1998)]
    abbr = {"LAR": "LA", "WSH": "WAS"}
    gameday = pd.to_datetime(old["date"])
    weekday = gameday.dt.day_name()
    return pd.DataFrame({
        "season": old["season"],
        "game_type": old["playoff"].map(lambda p: "POST" if p else "REG"),
        "gameday": old["date"],
        "weekday": weekday,
        "gametime": weekday.map(lambda d: "20:00" if d == "Monday" else "13:00"),
        "home_team": old["home.abbr"].replace(abbr),
        "away_team": old["visitor.abbr"].replace(abbr),
        "home_score": old["home.score"],
        "away_score": old["visitor.score"],
    })


def load_cowboys_games():
    """Load every Cowboys game, described from Dallas's side."""
    games = pd.concat([load_1990s(), pd.read_csv("data/games.csv")], ignore_index=True)
    games["home_team"] = games["home_team"].replace(FRANCHISE)
    games["away_team"] = games["away_team"].replace(FRANCHISE)
    games["gameday"] = pd.to_datetime(games["gameday"])

    dal = games[(games["home_team"] == "DAL") | (games["away_team"] == "DAL")].copy()
    dal["dal_home"] = dal["home_team"] == "DAL"
    dal["opponent"] = dal["away_team"].where(dal["dal_home"], dal["home_team"])
    dal["dal_score"] = dal["home_score"].where(dal["dal_home"], dal["away_score"])
    dal["opp_score"] = dal["away_score"].where(dal["dal_home"], dal["home_score"])

    # Primetime = night kickoff (7 p.m. ET or later) on Thursday, Sunday or Monday.
    # A few old games have no kickoff time listed; treat those as afternoon games.
    kick_hour = pd.to_numeric(dal["gametime"].str[:2], errors="coerce").fillna(13)
    dal["primetime"] = (kick_hour >= 19) & dal["weekday"].isin(PRIMETIME_DAYS)
    return dal


def rank_wins(dal, target):
    """Score every past win over target's opponent. Max score is 100."""
    wins = dal[
        (dal["opponent"] == target["opponent"])
        & (dal["game_type"] == "REG")
        & (dal["dal_score"] > dal["opp_score"])
    ].copy()

    wins["pts_site"] = (wins["dal_home"] == target["dal_home"]) * 35
    wins["pts_day"] = (wins["weekday"] == target["weekday"]) * 15
    wins["pts_prime"] = (wins["primetime"] == target["primetime"]) * 10

    gap = (wins["gameday"].dt.day_of_year - target["gameday"].day_of_year).abs()
    gap = gap.where(gap <= 182, 365 - gap)  # wrap around New Year's
    wins["pts_calendar"] = (30 - gap / 3).clip(lower=0)

    margin = wins["dal_score"] - wins["opp_score"]
    wins["pts_margin"] = margin.clip(upper=21) / 21 * 10

    pts = ["pts_site", "pts_day", "pts_prime", "pts_calendar", "pts_margin"]
    wins["score"] = wins[pts].sum(axis=1).round(1)

    # Shuffle first so exact ties come out in random order, then rank
    return wins.sample(frac=1).sort_values("score", ascending=False, kind="stable")


def describe(g):
    """Short text for one game, from the Cowboys' side."""
    where = "vs" if g["dal_home"] else "at"
    return f"{g['gameday']:%a, %b %-d, %Y}  |  {where} {NAMES[g['opponent']]}"


def load_videos():
    """Optional videos.csv: date,youtube_id rows you add by hand as you find videos."""
    path = Path("videos.csv")
    if not path.exists():
        return {}
    v = pd.read_csv(path, dtype=str)
    return dict(zip(v["date"], v["youtube_id"]))


def show_top(dal, upcoming, videos, n):
    """Print the n best matches for each upcoming game, video or not. Saves nothing."""
    for _, target in upcoming.iterrows():
        print(describe(target))
        for _, g in rank_wins(dal, target).head(n).iterrows():
            day = f"{g['gameday']:%Y-%m-%d}"
            has_video = "video" if day in videos else ""
            print(f"   {g['score']:5.1f}  {day}  {'home' if g['dal_home'] else 'away'}  "
                  f"{int(g['dal_score'])}-{int(g['opp_score']):<3}  {has_video}")
        print()


def main():
    parser = argparse.ArgumentParser(description="Cowboys Rewatch matcher")
    parser.add_argument("--top", type=int, metavar="N",
                        help="just list the N best matches per game (doesn't save anything)")
    args = parser.parse_args()

    dal = load_cowboys_games()
    videos = load_videos()
    today = pd.Timestamp(date.today())
    upcoming = dal[dal["gameday"] >= today].sort_values("gameday")

    if args.top:
        show_top(dal, upcoming, videos, args.top)
        return

    results = []
    for _, target in upcoming.iterrows():
        ranked = rank_wins(dal, target)
        if ranked.empty:
            print(f"{describe(target)}: no past wins over this opponent")
            continue
        # Offer the 3 highest-scoring games that have a video.
        # If none have a video yet, offer the single top score with no video.
        ranked["date_str"] = ranked["gameday"].dt.strftime("%Y-%m-%d")
        with_video = ranked[ranked["date_str"].isin(videos)]
        choices = with_video.head(3) if not with_video.empty else ranked.head(1)

        options = []
        for _, g in choices.iterrows():
            options.append({
                "date": g["date_str"],
                "label": f"{g['gameday']:%a, %b %-d, %Y}  |  {'Home' if g['dal_home'] else 'Away'}",
                "result": f"Cowboys {int(g['dal_score'])}, "
                          f"{NAMES[g['opponent']]} {int(g['opp_score'])}",
                "score": float(g["score"]),
                "youtube_id": videos.get(g["date_str"]),
            })

        results.append({
            "date": f"{target['gameday']:%Y-%m-%d}",
            "upcoming": describe(target) + ("  |  Primetime" if target["primetime"] else ""),
            "options": options,
        })
        picks = ", ".join(f"{o['date']} ({o['score']})" for o in options)
        print(f"{describe(target)}  ->  {picks}")

    out = {"generated": f"{date.today():%Y-%m-%d}", "games": results}
    Path("matches.json").write_text(json.dumps(out, indent=2))
    print(f"\nSaved {len(results)} picks to matches.json")


if __name__ == "__main__":
    main()
