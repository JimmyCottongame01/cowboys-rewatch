"""Find the next Cowboys game and every past regular-season win over that opponent."""
from datetime import date

import pandas as pd

# Teams that moved cities: map old abbreviations to today's, so the
# St. Louis Rams count as the same opponent as the LA Rams.
FRANCHISE = {"STL": "LA", "SD": "LAC", "OAK": "LV"}

# 1. Load every game and clean it up
games = pd.read_csv("data/games.csv")
games["home_team"] = games["home_team"].replace(FRANCHISE)
games["away_team"] = games["away_team"].replace(FRANCHISE)
games["gameday"] = pd.to_datetime(games["gameday"])

# 2. Keep only Cowboys games, and describe each one from Dallas's side
dal = games[(games["home_team"] == "DAL") | (games["away_team"] == "DAL")].copy()
dal["dal_home"] = dal["home_team"] == "DAL"
dal["opponent"] = dal["away_team"].where(dal["dal_home"], dal["home_team"])
dal["dal_score"] = dal["home_score"].where(dal["dal_home"], dal["away_score"])
dal["opp_score"] = dal["away_score"].where(dal["dal_home"], dal["home_score"])

# 3. The next game is the earliest one dated today or later
today = pd.Timestamp(date.today())
next_game = dal[dal["gameday"] >= today].sort_values("gameday").iloc[0]

# 4. Hard filters: same opponent, regular season, Cowboys won
wins = dal[
    (dal["opponent"] == next_game["opponent"])
    & (dal["game_type"] == "REG")
    & (dal["dal_score"] > dal["opp_score"])
]

# 5. Show the results
where = "vs" if next_game["dal_home"] else "at"
print(f"NEXT GAME: {next_game['gameday']:%a %b %d, %Y} {where} {next_game['opponent']} "
      f"({next_game['weekday']} {next_game['gametime']} ET)")
print(f"\n{len(wins)} past regular-season wins over {next_game['opponent']}:\n")
for _, g in wins.sort_values("gameday").iterrows():
    side = "home" if g["dal_home"] else "away"
    print(f"  {g['gameday']:%Y-%m-%d} {g['weekday']:<9} {g['gametime']}  {side:<4}  "
          f"{int(g['dal_score'])}-{int(g['opp_score'])}")
