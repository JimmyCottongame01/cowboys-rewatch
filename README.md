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

## Set up your own copy

**Cowboys fans:** follow the steps below as written.

**Fans of any other team:** follow the same steps, plus the edits in [Using it for a different team](#using-it-for-a-different-team) before step 3.

**Heads-up: you supply the videos.** The app doesn't find or download games. It only plays YouTube videos that you look up and list yourself. Without any, it still works, but each game shows a single card with no thumbnail and a "No video linked" message.

**1. Fork or clone this repo, then set up Python** (3.10+; I used WSL Ubuntu):

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install pandas
```

**2. Download the game data** (not stored in the repo):

```bash
mkdir -p data
curl -L -o data/games.csv https://github.com/nflverse/nfldata/raw/master/data/games.csv
curl -L -o data/games_1970-2001.csv https://github.com/thebigez8/NFLelo/raw/master/data/nfl_results_1970-2001.csv
```

**3. See which games to look for.** This lists the 10 best matches for each remaining game and doesn't save anything:

```bash
python3 matcher.py --top 10
```

**4. Find those games on YouTube.** Search for the matchup and year (for example, "Cowboys Rams 2002 full game"), and check that the video's date and final score match the game. The **video ID** is the part of the link after `v=`. In `https://www.youtube.com/watch?v=WWFfY9FnQYQ`, the ID is `WWFfY9FnQYQ`.

**5. List your videos in `videos.csv`** in the project folder: a header line, then one game per line with the game's date (`YYYY-MM-DD`, as shown by `--top`) and its video ID:

```
date,youtube_id
2002-09-29,WWFfY9FnQYQ
2014-09-21,p564Gzg_20k
```

This file is in `.gitignore`, so it stays on your computer. The IDs do end up in the public `matches.json`, though, so stick to videos you're comfortable linking publicly.

**6. Build the picks:**

```bash
python3 matcher.py    # writes matches.json: the top 3 matches with videos for each remaining game
```

**7. Publish `matches.json` with GitHub Pages.** Commit and push, then in your repo go to **Settings → Pages**, choose branch **main** and folder **/(root)**, and save. Your file will be at `https://<your-username>.github.io/<your-repo>/matches.json`. GitHub usernames show up in lowercase in that address.

**8. Point the channel at your file.** In `roku/components/MainScene.brs`, replace the address in `matchesUrl()` with yours. (Otherwise the channel shows my picks.)

**9. Install the channel on your Roku.**
- Turn on developer mode with the remote: **Home ×3, Up ×2, Right, Left, Right, Left, Right**. Note the IP address shown, accept the terms, and set a password.
- Zip the **contents** of `roku/` (the `manifest` file has to be at the top level of the zip, not inside a `roku` folder).
- In a browser on the same Wi-Fi, go to `http://<roku-ip>`, sign in as `rokudev`, upload the zip, and click **Install with zip**.

**Each week after that:** add videos for the newly listed games to `videos.csv`, rerun `python3 matcher.py`, commit and push. The channel picks up the new `matches.json` the next time it opens; no reinstall needed.

**Tip:** to open a video, the channel asks Roku to launch the YouTube app. If YouTube was left running in the background (you pressed Home instead of exiting), it may resume where you left off instead of opening the new video. Exit YouTube with Back to avoid that.

## Using it for a different team

The code is built around the Cowboys, but the game data covers every team, so switching takes a few edits. Use your team's code from this list:

`ARI ATL BAL BUF CAR CHI CIN CLE DAL DEN DET GB HOU IND JAX KC LA LAC LV MIA MIN NE NO NYG NYJ PHI PIT SEA SF TB TEN WAS`

Teams that moved are already merged into one franchise (St. Louis/LA Rams = `LA`, San Diego/LA Chargers = `LAC`, Oakland/Las Vegas Raiders = `LV`).

**In `matcher.py`** (example for the Bears, `CHI`):

1. In `load_cowboys_games()`, change all three `"DAL"` to your team's code:
   ```python
   dal = games[(games["home_team"] == "CHI") | (games["away_team"] == "CHI")].copy()
   dal["dal_home"] = dal["home_team"] == "CHI"
   ```
   (The `dal` names are just labels and can stay as they are.)
2. In the `NAMES` list near the top, add the Cowboys, since they're now a possible opponent. Without this line the matcher stops with an error the first time it reaches a game against Dallas:
   ```python
   "DAL": "Cowboys",
   ```
3. Near the bottom, in the `"result"` line, change `Cowboys` to your team's name:
   ```python
   "result": f"Bears {int(g['dal_score'])}, "
   ```

**In the Roku channel** (rebranding is optional; it works without it):

- `roku/manifest`: change `title=Cowboys Rewatch`
- `roku/components/MainScene.xml`: change the `COWBOYS REWATCH` title text
- `roku/images/`: replace `icon_hd.png` (290×218), `icon_fhd.png` (540×405) and `splash_fhd.jpg` (1920×1080) with your own images at the same sizes and file names, since the title is part of those pictures. `bg.jpg` has no text and can stay.

Then continue with step 3. `--top 10` will list matches for your team's upcoming games.

## How I built it

I built this with Claude (Anthropic's AI) as a pair programmer. I set the requirements and made the design calls; Claude helped write and debug the Python and BrightScript and walked me through the Linux and Git commands, which I ran myself to learn them.

## Credits

- Game data: [nflverse/nfldata](https://github.com/nflverse/nfldata) (1999–present) and [thebigez8/NFLelo](https://github.com/thebigez8/NFLelo) (1990–1998)
- Font: [Anton](https://fonts.google.com/specimen/Anton), SIL Open Font License (included in `roku/fonts/`)
- Videos open in the YouTube app; this project doesn't host or download any video. Not affiliated with the Dallas Cowboys or the NFL.
