import math
from extensions import db
from models import Stage, Group, GroupMember, Match, Series, SeriesGame
from logic.draw import split_into_groups, round_robin_rounds, first_round_pairings, bracket_size

_GROUP_NAMES = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def activate_stage(stage, participants):
    """Generate draw and activate a stage. Caller must commit."""
    stage.status = 'active'
    if stage.type in ('group', 'performance'):
        _activate_group_stage(stage, participants)
    elif stage.type == 'playoff':
        _activate_playoff_stage(stage, participants)
    db.session.flush()


def is_stage_complete(stage):
    """Return True when every match / series in the stage is resolved."""
    if stage.type in ('group', 'performance'):
        pending = (
            Match.query
            .join(Group)
            .filter(Group.stage_id == stage.id, Match.status == 'pending')
            .count()
        )
        return pending == 0
    if stage.type == 'playoff':
        active = Series.query.filter_by(stage_id=stage.id, status='active').count()
        return active == 0
    return False


def collect_qualifiers(stage):
    """
    Return qualifiers from a finished group/performance stage.
    Interleaved by rank: 1st from each group, then 2nd, …
    """
    from logic.standings import calculate_standings

    n = stage.config.get('qualifiers_per_group', 2)
    groups = sorted(stage.groups, key=lambda g: g.name)
    group_standings = [calculate_standings(g) for g in groups]

    qualifiers = []
    for rank in range(n):
        for standings in group_standings:
            if rank < len(standings):
                qualifiers.append(standings[rank]['participant'])
    return qualifiers


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _activate_group_stage(stage, participants):
    num_groups = stage.config.get('num_groups', 1)
    grouped = split_into_groups(participants, num_groups)

    for gi, group_players in enumerate(grouped):
        g = Group(stage_id=stage.id, name=_GROUP_NAMES[gi])
        db.session.add(g)
        db.session.flush()

        for p in group_players:
            db.session.add(GroupMember(group_id=g.id, participant_id=p.id))

        for round_num, round_matches in enumerate(round_robin_rounds(group_players), 1):
            for home, away in round_matches:
                db.session.add(Match(
                    group_id=g.id,
                    round=round_num,
                    home_id=home.id,
                    away_id=away.id,
                ))


def _activate_playoff_stage(stage, participants):
    wins_default = stage.config.get('wins_needed_default', 2)
    round_overrides = stage.config.get('round_overrides', {})

    n = len(participants)
    size = bracket_size(n)
    num_rounds = int(math.log2(size))

    def wins_for(r):
        return round_overrides.get(_round_name(r, num_rounds), wins_default)

    # Create all series slots across all rounds upfront
    for r in range(1, num_rounds + 1):
        for pos in range(size // (2 ** r)):
            db.session.add(Series(
                stage_id=stage.id,
                round=r,
                position=pos,
                wins_needed=wins_for(r),
                status='pending',
            ))
    db.session.flush()

    # Seed round-1 participants
    pairings = first_round_pairings(participants)
    r1 = (Series.query
          .filter_by(stage_id=stage.id, round=1)
          .order_by(Series.position)
          .all())

    for s, (p1, p2) in zip(r1, pairings):
        s.p1_id = p1.id if p1 else None
        s.p2_id = p2.id if p2 else None

        if p1 is None or p2 is None:
            actual = p1 or p2
            if actual:
                s.winner_id = actual.id
                s.status = 'finished'
                _advance_winner(s)
        else:
            s.status = 'active'


def _advance_winner(series):
    """Place winner of a series into the correct slot of the next round."""
    next_series = (Series.query
                   .filter_by(
                       stage_id=series.stage_id,
                       round=series.round + 1,
                       position=series.position // 2,
                   )
                   .first())
    if next_series is None:
        return  # was the final

    if series.position % 2 == 0:
        next_series.p1_id = series.winner_id
    else:
        next_series.p2_id = series.winner_id

    if next_series.p1_id and next_series.p2_id:
        next_series.status = 'active'


def _round_name(r, total):
    if r == total:
        return 'final'
    if r == total - 1:
        return 'semifinal'
    if r == total - 2:
        return 'quarterfinal'
    return f'round{r}'
