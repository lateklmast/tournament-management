from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from extensions import db
from models import Tournament, Participant, Stage
from logic.progression import activate_stage, collect_qualifiers, is_stage_complete

bp = Blueprint('tournament', __name__)


@bp.route('/')
def index():
    tournaments = Tournament.query.order_by(Tournament.created_at.desc()).all()
    return render_template('index.html', tournaments=tournaments)


@bp.route('/turnaj/novy', methods=['GET', 'POST'])
def new():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        raw = request.form.get('participants', '').strip()
        names = [n.strip() for n in raw.splitlines() if n.strip()]

        if not name:
            flash('Zadejte název turnaje.', 'danger')
            return render_template('tournament/new.html')
        if len(names) < 2:
            flash('Zadejte alespoň 2 účastníky.', 'danger')
            return render_template('tournament/new.html')

        t = Tournament(name=name)
        db.session.add(t)
        db.session.flush()
        for i, n in enumerate(names):
            db.session.add(Participant(tournament_id=t.id, name=n, seed=i + 1))
        db.session.commit()
        return redirect(url_for('tournament.setup_stages', tid=t.id))

    return render_template('tournament/new.html')


@bp.route('/turnaj/<int:tid>/faze', methods=['GET', 'POST'])
def setup_stages(tid):
    t = Tournament.query.get_or_404(tid)
    if t.status != 'setup':
        return redirect(url_for('tournament.detail', tid=tid))

    if request.method == 'POST':
        Stage.query.filter_by(tournament_id=t.id).delete()
        order = 1

        db.session.add(Stage(
            tournament_id=t.id, order=order, type='group',
            name=request.form.get('group1_name', 'Základní skupiny'),
            config={
                'num_groups': int(request.form.get('group1_num_groups', 1)),
                'qualifiers_per_group': int(request.form.get('group1_qualifiers', 2)),
            },
        ))
        order += 1

        if request.form.get('use_perf'):
            db.session.add(Stage(
                tournament_id=t.id, order=order, type='performance',
                name=request.form.get('perf_name', 'Výkonnostní skupiny'),
                config={
                    'num_groups': int(request.form.get('perf_num_groups', 1)),
                    'qualifiers_per_group': int(request.form.get('perf_qualifiers', 2)),
                },
            ))
            order += 1

        for i, po_name in enumerate(request.form.getlist('po_name[]')):
            if not po_name.strip():
                continue
            wins_list = request.form.getlist('po_wins[]')
            overrides_list = request.form.getlist('po_overrides[]')
            counts_list = request.form.getlist('po_count[]')
            db.session.add(Stage(
                tournament_id=t.id, order=order, type='playoff',
                name=po_name.strip(),
                config={
                    'wins_needed_default': int(wins_list[i]) if i < len(wins_list) else 2,
                    'round_overrides': _parse_overrides(overrides_list[i] if i < len(overrides_list) else ''),
                    'participants_count': int(counts_list[i]) if i < len(counts_list) and counts_list[i] else 0,
                },
            ))
            order += 1

        db.session.commit()
        return redirect(url_for('tournament.detail', tid=tid))

    return render_template('tournament/setup_stages.html', tournament=t)


@bp.route('/turnaj/<int:tid>')
def detail(tid):
    t = Tournament.query.get_or_404(tid)
    active_stage = next((s for s in t.stages if s.status == 'active'), None)
    return render_template('tournament/detail.html', tournament=t, active_stage=active_stage)


@bp.route('/turnaj/<int:tid>/start', methods=['POST'])
def start(tid):
    t = Tournament.query.get_or_404(tid)
    if t.status != 'setup' or not t.stages:
        abort(400)

    first = t.stages[0]
    activate_stage(first, t.participants)
    t.status = 'running'
    db.session.commit()
    return redirect(url_for('stage.view', sid=first.id))


@bp.route('/turnaj/<int:tid>/postoupit', methods=['POST'])
def advance(tid):
    t = Tournament.query.get_or_404(tid)
    current = next((s for s in t.stages if s.status == 'active'), None)
    if not current:
        abort(400)

    if not is_stage_complete(current):
        flash('Nejsou odehrány všechny zápasy.', 'danger')
        return redirect(url_for('stage.view', sid=current.id))

    current.status = 'finished'

    pending_stages = [s for s in t.stages if s.status == 'pending']
    if not pending_stages:
        t.status = 'finished'
        db.session.commit()
        return redirect(url_for('tournament.detail', tid=tid))

    if current.type in ('group', 'performance'):
        pool = collect_qualifiers(current)
    else:
        pool = []

    for ns in pending_stages:
        if ns.type == 'playoff':
            count = ns.config.get('participants_count', 0)
            batch, pool = (pool[:count], pool[count:]) if count and count < len(pool) else (pool, [])
            activate_stage(ns, batch)
        else:
            activate_stage(ns, pool)
            pool = []
            break

    db.session.commit()
    return redirect(url_for('stage.view', sid=pending_stages[0].id))


def _parse_overrides(raw):
    """'final:3, semifinal:2' → {'final': 3, 'semifinal': 2}"""
    result = {}
    for part in raw.split(','):
        if ':' in part:
            k, v = part.split(':', 1)
            try:
                result[k.strip().lower()] = int(v.strip())
            except ValueError:
                pass
    return result
