# Cowboys Rewatch

**Why watch a game you'll probably lose when you can rewatch one you already won?**

Cowboys Rewatch looks at each upcoming Dallas Cowboys game, scores every past Cowboys win over that same opponent for how closely it matches, and puts the best matches on my TV as a custom Roku channel. Pick a thumbnail, press OK, and the game opens on YouTube.

![Home screen: the next game and its three best rewatch matches](docs/home.jpg)

---

## The problem

Game day doesn't always go our way. I wanted a "comfort rewatch": for any upcoming game, find a past win that *feels* like the same game (same opponent, same setting, same time of year) so there's a guaranteed happy ending on the TV instead.

That turned into a small end-to-end system: a data pipeline, a weighted decision model, a hosted output file, and an app running on a real device.

## Requirements, and how they changed

I treated this like a requirements exercise with myself as the stakeholder. The spec changed a lot as I tested it against real games:

| Started as | Became | Why |
|---|---|---|
| Opponent is one factor in the score | **Same opponent is a hard filter** | A rewatch against a different team doesn't feel like the same game |
| Recency weighted heavily | **No recency weighting; 1990s included** | Recent games are still fresh in my memory. Older wins are more fun to rediscover |
| Weather, quarterbacks, coaches, surface | **Dropped** | Added complexity without making matches feel better |
| "Time slot" as one exact match | **Split into day of week + primetime** | Sunday noon and Sunday late afternoon should count as the same; Sunday vs. Monday night shouldn't |
| Playoff stakes scored | **Playoff games excluded entirely** | I only want regular-season comparisons |
| No margin factor | **Margin of victory added, blowouts score higher** | A rewatch should be stress-free |
| Best score always wins | **Best score *that has a video* wins** | A perfect match is useless if it can't be watched |

## The scoring model

**Hard filters:** same opponent · Cowboys won · regular season · 1990 or later

| Factor | Points | How it's scored |
|---|---|---|
| Home or away | 35 | Same site as the upcoming game. Old and new home stadiums count the same; neutral sites use the official designation |
| Day of the week | 15 | Same weekday |
| Primetime | 10 | Both night games (Thursday, Sunday or Monday Night Football) or both day games |
| Time of year | 30 | Full points for the same calendar date, minus 1 point per 3 days apart (year ignored, wraps around New Year's) |
| Margin of victory | 10 | Full points for a 21+ point win, scaled down from there |
| **Total** | **100** | Exact ties are broken at random |

Example: for a Monday night game at Seattle in early December, the top match was the Dec. 6, 2004 Monday night comeback at Seattle (43–39), which matches on almost every factor and scores 91.6.

## Architecture

```mermaid
flowchart LR
    A[nflverse games.csv<br/>1999 to today] --> C[matcher.py]
    B[1970-2001 results<br/>used for 1990-1998] --> C
    V[videos.csv<br/>date to YouTube ID] --> C
    C --> J[matches.json]
    J -->|git push| P[GitHub Pages]
    P -->|downloaded on launch| R[Roku channel]
    R -->|OK on a card| Y[YouTube app]
```

- **`matcher.py`** (Python, pandas) loads every Cowboys game, applies the filters and the scoring model to each remaining game on the schedule, and writes the top 3 matches that have videos to `matches.json`.
- **GitHub Pages** hosts `matches.json` at a public URL, so the TV gets new picks without reinstalling anything.
- **The Roku channel** (BrightScript + SceneGraph, in [`roku/`](roku/)) downloads that file each time it opens and shows the next game with three thumbnail cards. A Schedule screen lists every remaining game. Back steps through the screens one at a time, and exits from the home screen.

![Schedule screen: every remaining game on the 2026 schedule](docs/schedule.jpg)

## Challenges and what I learned

- **The Roku blocked my first launch method (HTTP 403).** My first approach sent a command to the Roku's local control API from inside the channel. The Roku refused it even with network control set to Permissive. Switching to Roku's built-in App Manager (`roAppManager.LaunchApp`) worked. Lesson: when a device rejects a request, test a different route before fighting the permission.
- **YouTube "remembered" where I left off.** Roku's Instant Resume keeps apps running in the background, and a resumed YouTube app ignores a request to open a specific video. Exiting YouTube with Back instead of Home avoids it. I documented this as a known limitation rather than working around it.
- **The data only went back to 1999.** I added a second dataset to bring in 1990–1998, mapped its team codes to match the first, and handled what it was missing: it has no kickoff times, so 1990s Monday games are treated as primetime and everything else as a day game.
- **A video was tied to the wrong game.** I labeled a video with the wrong season, so the app showed one game and played another. Now I confirm each video's date and final score before adding it to `videos.csv`.
- **Teams move.** The St. Louis/LA Rams, San Diego/LA Chargers and Oakland/Las Vegas Raiders are each treated as one franchise so their history counts.

## How to run it

**Matcher** (Python 3.10+, tested in WSL Ubuntu):

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install pandas
mkdir -p data
curl -L -o data/games.csv https://github.com/nflverse/nfldata/raw/master/data/games.csv
curl -L -o data/games_1970-2001.csv https://github.com/thebigez8/NFLelo/raw/master/data/nfl_results_1970-2001.csv

python3 matcher.py            # writes matches.json for every remaining game
python3 matcher.py --top 8    # just lists the 8 best matches per game (saves nothing)
```

Add videos in `videos.csv` (`date,youtube_id`, one game per line), rerun the matcher, and push. GitHub Pages republishes `matches.json` within a couple of minutes.

**Roku channel:** turn on developer mode (on the remote: Home ×3, Up ×2, Right, Left, Right, Left, Right), zip the contents of `roku/`, and upload it at `http://<roku-ip>` → Install with zip.

## How I built it

I built this with Claude (Anthropic's AI) as a pair programmer. I set the requirements and made the design calls; Claude helped write and debug the Python and BrightScript and walked me through the Linux and Git commands, which I ran myself to learn them.

## Credits

- Game data: [nflverse/nfldata](https://github.com/nflverse/nfldata) (1999–present) and [thebigez8/NFLelo](https://github.com/thebigez8/NFLelo) (1990–1998)
- Font: [Anton](https://fonts.google.com/specimen/Anton), SIL Open Font License (included in `roku/fonts/`)
- Videos open in the YouTube app; this project doesn't host or download any video. Not affiliated with the Dallas Cowboys or the NFL.
