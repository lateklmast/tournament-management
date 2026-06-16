def calculate_standings(group, scoring=None):
    """
    Calculate standings for a round-robin group.
    Returns list of row dicts sorted by pts desc, gd desc, gf desc, name asc.
    """
    if scoring is None:
        scoring = {'win': 2, 'draw': 1, 'loss': 0}

    stats = {}
    for member in group.members:
        p = member.participant
        stats[p.id] = {
            'participant': p,
            'gp': 0, 'w': 0, 'd': 0, 'l': 0,
            'gf': 0, 'ga': 0, 'gd': 0, 'pts': 0,
        }

    for match in group.matches:
        if match.status != 'finished':
            continue
        h, a = match.home_id, match.away_id
        hs, as_ = match.home_score, match.away_score
        if h not in stats or a not in stats:
            continue

        for pid in (h, a):
            stats[pid]['gp'] += 1
        stats[h]['gf'] += hs
        stats[h]['ga'] += as_
        stats[a]['gf'] += as_
        stats[a]['ga'] += hs
        stats[h]['gd'] += hs - as_
        stats[a]['gd'] += as_ - hs

        if hs > as_:
            stats[h]['w'] += 1
            stats[a]['l'] += 1
            stats[h]['pts'] += scoring['win']
            stats[a]['pts'] += scoring['loss']
        elif hs < as_:
            stats[a]['w'] += 1
            stats[h]['l'] += 1
            stats[a]['pts'] += scoring['win']
            stats[h]['pts'] += scoring['loss']
        else:
            stats[h]['d'] += 1
            stats[a]['d'] += 1
            stats[h]['pts'] += scoring['draw']
            stats[a]['pts'] += scoring['draw']

    rows = list(stats.values())
    rows.sort(key=lambda x: (-x['pts'], -x['gd'], -x['gf'], x['participant'].name))
    for i, row in enumerate(rows):
        row['pos'] = i + 1
        row['pct'] = round(row['pts'] / (row['gp'] * 2), 3) if row['gp'] else 0.0
    return rows
