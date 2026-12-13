# Champion Heat Index
Which city is the hottest place to see pro sports championships? Every title counts, but recent ones count for more: a title is worth `1 / years since it was won`, with the reigning champion worth a full point. A city's heat index is the sum across MLB, NFL, NBA, MLS and NHL.

The write-up and interactive charts are at [tlee753.com/blog/champ-heat-index](https://tlee753.com/blog/champ-heat-index/), which keeps its own copy of the data.

![Heat map](cover.webp)

### Updating
1. Add the new winners to `data/winners.csv`. Leave a cell blank if that final hasn't been played yet.
2. First title for a US city? Add its coordinates to `data/cities.csv`.
3. Run the script, then copy the results to the website repo (assumed to sit next to this one).
4. Commit and push both.

```bash
python3 champ_heat_index.py
cp data/{champ-heat-*.csv,winners.csv,usa-states.json} cover.webp ../tlee753.github.io/content/blog/champ-heat-index/
```

It only needs Python 3. The cover image is also redrawn if `rsvg-convert` and `ffmpeg` are installed. The website post also quotes a few scores in its text, which need changing by hand.

### Files
| File | What it is |
| ---- | ---------- |
| `data/winners.csv` | **Input:** champion city per sport, per year |
| `data/cities.csv` | **Input:** coordinates for the map (US cities only) |
| `data/usa-states.json` | **Input:** US state outlines |
| `data/champ-heat-index.csv` | Current score per city, split by sport |
| `data/champ-heat-map.csv` | Current score and location per US city (`1` = latitude, `0` = longitude) |
| `data/champ-heat-history.csv` | Top city and its score for every year since 1903 |
| `cover.webp` | The map as a picture |
