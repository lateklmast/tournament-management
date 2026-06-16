from flask import Blueprint, render_template, request, redirect, url_for, flash
from extensions import db
from models import Series, SeriesGame
from logic.progression import _advance_winner

bp = Blueprint('series', __name__)


@bp.route('/serie/<int:sid>', methods=['GET', 'POST'])
def game(sid):
    series = Series.query.get_or_404(sid)

    if request.method == 'POST':
        if series.status == 'finished':
            flash('Série je již ukončena.', 'danger')
            return redirect(url_for('stage.view', sid=series.stage_id))

        try:
            p1s = int(request.form['p1_score'])
            p2s = int(request.form['p2_score'])
        except (KeyError, ValueError):
            flash('Zadejte platné skóre.', 'danger')
            return render_template('series/game.html', series=series)

        if p1s < 0 or p2s < 0:
            flash('Skóre nemůže být záporné.', 'danger')
            return render_template('series/game.html', series=series)

        if p1s == p2s:
            flash('Remíza v play-off není povolena – výsledek musí rozhodnout hru.', 'danger')
            return render_template('series/game.html', series=series)

        db.session.add(SeriesGame(
            series_id=series.id,
            game_number=len(series.games) + 1,
            p1_score=p1s,
            p2_score=p2s,
        ))
        db.session.flush()
        db.session.refresh(series)

        if series.p1_wins >= series.wins_needed:
            series.winner_id = series.p1_id
            series.status = 'finished'
            _advance_winner(series)
        elif series.p2_wins >= series.wins_needed:
            series.winner_id = series.p2_id
            series.status = 'finished'
            _advance_winner(series)

        db.session.commit()
        return redirect(url_for('stage.view', sid=series.stage_id))

    return render_template('series/game.html', series=series)


@bp.route('/serie/<int:sid>/zrusit-hru', methods=['POST'])
def remove_last_game(sid):
    series = Series.query.get_or_404(sid)
    if series.games:
        db.session.delete(series.games[-1])
        if series.status == 'finished':
            series.status = 'active'
            series.winner_id = None
        db.session.commit()
    return redirect(url_for('stage.view', sid=series.stage_id))
