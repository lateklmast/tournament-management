from flask import Blueprint, render_template, request, redirect, url_for, flash
from extensions import db
from models import Match

bp = Blueprint('match', __name__)


@bp.route('/zapas/<int:mid>', methods=['GET', 'POST'])
def result(mid):
    match = Match.query.get_or_404(mid)

    if request.method == 'POST':
        try:
            hs = int(request.form['home_score'])
            as_ = int(request.form['away_score'])
        except (KeyError, ValueError):
            flash('Zadejte platné skóre.', 'danger')
            return render_template('match/result.html', match=match)

        if hs < 0 or as_ < 0:
            flash('Skóre nemůže být záporné.', 'danger')
            return render_template('match/result.html', match=match)

        match.home_score = hs
        match.away_score = as_
        match.status = 'finished'
        db.session.commit()
        return redirect(url_for('stage.view', sid=match.group.stage_id))

    return render_template('match/result.html', match=match)


@bp.route('/zapas/<int:mid>/reset', methods=['POST'])
def reset(mid):
    match = Match.query.get_or_404(mid)
    match.home_score = None
    match.away_score = None
    match.status = 'pending'
    db.session.commit()
    return redirect(url_for('stage.view', sid=match.group.stage_id))
