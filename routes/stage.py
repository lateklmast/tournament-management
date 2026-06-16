from flask import Blueprint, render_template
from models import Stage
from logic.standings import calculate_standings

bp = Blueprint('stage', __name__)


@bp.route('/stage/<int:sid>')
def view(sid):
    stage = Stage.query.get_or_404(sid)

    if stage.type in ('group', 'performance'):
        groups_data = [
            {
                'group': g,
                'standings': calculate_standings(g),
                'qualifiers_n': stage.config.get('qualifiers_per_group', 2),
            }
            for g in stage.groups
        ]
        return render_template('stage/group.html', stage=stage, groups_data=groups_data)

    if stage.type == 'playoff':
        max_r = max((s.round for s in stage.series_list), default=1)
        rounds = [
            {
                'round': r,
                'label': _round_label(r, max_r),
                'series': [s for s in stage.series_list if s.round == r],
            }
            for r in range(1, max_r + 1)
        ]
        return render_template('stage/playoff.html', stage=stage, rounds=rounds)

    return render_template('stage/group.html', stage=stage, groups_data=[])


def _round_label(r, total):
    if r == total:
        return 'Finále'
    if r == total - 1:
        return 'Semifinále'
    if r == total - 2:
        return 'Čtvrtfinále'
    return f'Kolo {r}'
