#!/usr/bin/env python3
"""Regenerate the Champion Heat Index from data/winners.csv.

To update:
  1. add the new winners to data/winners.csv (leave a cell blank if not played yet)
  2. run: python3 champ_heat_index.py

Writes data/champ-heat-index.csv, champ-heat-map.csv and champ-heat-history.csv, and redraws
cover.webp when rsvg-convert and ffmpeg are installed. Standard library only.

A title N years ago is worth 1 / (N + 1). The index and map count each sport from its own latest
champion, so every reigning champion is worth a full point; the history counts every sport from
the year being scored.
"""
import csv, json, math, shutil, subprocess, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
SPORTS = ['MLB', 'NFL', 'NBA', 'MLS', 'NHL']
OFF_MAP = {'Toronto', 'Montreal', 'Edmonton', 'Calgary', 'Ottawa', 'Vancouver'}  # not in the US


def read_csv(name):
    with open(DATA / name, newline='') as f:
        return list(csv.DictReader(f))


def read_winners():
    return {int(row['Year']): {s: (row[s] or '').strip() for s in SPORTS} for row in read_csv('winners.csv')}


def score(winners, city, sport, year):
    return sum(1 / (year - y + 1) for y, row in winners.items() if y <= year and row[sport] == city)


def write(name, header, rows):
    (DATA / name).write_text(''.join(','.join(map(str, r)) + '\n' for r in [header, *rows]))


def draw_cover(cities):
    """The heat map as a picture, sized so the website's 4:3 card and 5:2 hero crops both fit."""
    if not (shutil.which('rsvg-convert') and shutil.which('ffmpeg')):
        print('cover.webp skipped: needs rsvg-convert and ffmpeg')
        return
    scale = 1430 / 57.9  # px per degree of longitude
    point = lambda lon, lat: (590 + (lon + 124.8) * scale, 225 + (49.4 - lat) * scale / .75)
    ramp = ['5e4fa2', '3288bd', '66c2a5', 'abdda4', 'e6f598', 'fee08b', 'fdae61', 'f46d43', 'd53e4f', '9e0142']
    ramp = [bytes.fromhex(c) for c in ramp]

    def colour(value):
        t = min(value / 3.5, 1) * 9
        i = min(int(t), 8)
        return '#' + bytes(round(a + (b - a) * (t - i)) for a, b in zip(ramp[i], ramp[i + 1])).hex()

    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="2400" height="1350">'
           '<rect width="2400" height="1350" fill="#0b1a24"/>']
    for state in json.loads((DATA / 'usa-states.json').read_text())['features']:
        if state['properties']['name'] in ('Alaska', 'Hawaii', 'Puerto Rico'):
            continue
        shape = state['geometry']
        polygons = [shape['coordinates']] if shape['type'] == 'Polygon' else shape['coordinates']
        d = ''.join('M' + 'L'.join('%.1f %.1f' % point(*p[:2]) for p in ring) + 'Z'
                    for polygon in polygons for ring in polygon)
        svg.append(f'<path d="{d}" fill="#3a4a55" stroke="#8fa3b0" stroke-width="2.5" stroke-linejoin="round"/>')
    for _, value, lat, lon in reversed(cities):  # hottest last, on top
        x, y = point(float(lon), float(lat))
        corners = ' '.join(f'{x + 34 * math.sin(i * math.pi / 3):.1f},{y - 34 * math.cos(i * math.pi / 3):.1f}'
                           for i in range(6))
        svg.append(f'<polygon points="{corners}" fill="{colour(float(value))}" stroke="#fff" stroke-width="3.5"/>')
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / 'map.svg').write_text('\n'.join([*svg, '</svg>']))
        subprocess.run(['rsvg-convert', f'{tmp}/map.svg', '-o', f'{tmp}/map.png'], check=True)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{tmp}/map.png',
                        '-c:v', 'libwebp', '-quality', '88', str(ROOT / 'cover.webp')], check=True)


def main():
    winners = read_winners()
    cities = {c: None for row in winners.values() for c in row.values() if c}  # in order of first title
    latest = {s: max(y for y, row in winners.items() if row[s]) for s in SPORTS}

    index = []
    for city in cities:
        parts = [score(winners, city, s, latest[s]) for s in SPORTS]
        index.append((city, sum(parts), parts))
    index.sort(key=lambda r: -r[1])
    write('champ-heat-index.csv', ['City', 'Score', *SPORTS],
          [[c, f'{total:.3f}', *(f'{p:.3f}' for p in parts)] for c, total, parts in index])

    places = {r['City']: (r['Lat'], r['Lon']) for r in read_csv('cities.csv')}
    missing = [c for c in cities if c not in places and c not in OFF_MAP]
    assert not missing, f'add to data/cities.csv: {missing}'
    on_map = [(c, f'{total:.3f}', *places[c]) for c, total, _ in index if c in places]
    write('champ-heat-map.csv', ['City', 'Score', '1', '0'], on_map)

    history = []
    for year in winners:
        total, city = max(((sum(score(winners, c, s, year) for s in SPORTS), c) for c in cities),
                          key=lambda r: r[0])
        history.append((year, city, f'{total:.3f}'))
    write('champ-heat-history.csv', ['Year', 'City', 'Score'], history)

    draw_cover(on_map)
    print(*(f'{c}: {total:.3f}' for c, total, _ in index[:10]), sep='\n')


if __name__ == '__main__':
    main()
