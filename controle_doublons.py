"""Contrôle exploratoire sur les tours communs à deux fichiers de la même date."""
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
import argparse
import json
import pandas as pd
from derive import HERE, one_day
from statistiques import choose, effects


def select(paths):
    matches = defaultdict(set)
    ranked = []
    digests = set()
    for path in sorted(paths):
        rec = json.loads(path.read_text())
        if rec.get('error') or rec['digest'] in digests:
            continue
        digests.add(rec['digest'])
        ranked.append((-len(rec['turns']), path))
        for t, lon, lat, *_ in rec['turns']:
            matches[(round(t, 1), round(lon, 5), round(lat, 5))].add(path)
    shared = Counter(pair for hits in matches.values()
                     for pair in combinations(sorted(hits), 2))
    skip = set()
    for _, path in sorted(ranked):
        if path in skip:
            continue
        for (a, b), n in shared.items():
            if n >= 3 and path in (a, b):
                skip.add(b if path == a else a)
    return skip, [p for _, p in ranked]


def check(obs, src, dest):
    days = pd.read_csv(HERE/'inventaire-chelan.csv')
    frames = []
    total = 0
    for row in days.sort_values('date').itertuples():
        paths = sorted(obs.glob(row.date+'_*.json'))
        if len(paths) != row.fichiers:
            raise ValueError('Inventaire incomplet')
        skip, unique = select(paths)
        total += len(skip)
        if skip:
            print(row.date, len(skip), flush=True)
            data, _ = one_day(sorted(set(unique) - skip), row.date)
        else:
            data = pd.read_csv(src/(row.date+'.csv'))
        frames.append(data)
    study = choose(pd.concat(frames, ignore_index=True))
    out = pd.DataFrame(effects(study, '2024-2026', 'tours_communs'))
    out['additional_exclusions'] = total
    out.to_csv(dest, index=False, float_format='%.6f')
    print(out.to_string(index=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('observations', type=Path)
    parser.add_argument('episodes', type=Path)
    parser.add_argument('sortie', type=Path)
    args = parser.parse_args()
    check(args.observations, args.episodes, args.sortie)
