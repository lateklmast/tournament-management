from datetime import datetime
from extensions import db


class Tournament(db.Model):
    __tablename__ = 'tournaments'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    # setup | running | finished
    status = db.Column(db.String(20), nullable=False, default='setup')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    participants = db.relationship(
        'Participant', backref='tournament', lazy=True,
        cascade='all, delete-orphan', order_by='Participant.seed',
    )
    stages = db.relationship(
        'Stage', backref='tournament', lazy=True,
        cascade='all, delete-orphan', order_by='Stage.order',
    )


class Participant(db.Model):
    __tablename__ = 'participants'
    id = db.Column(db.Integer, primary_key=True)
    tournament_id = db.Column(db.Integer, db.ForeignKey('tournaments.id'), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    seed = db.Column(db.Integer, nullable=False, default=0)


class Stage(db.Model):
    __tablename__ = 'stages'
    id = db.Column(db.Integer, primary_key=True)
    tournament_id = db.Column(db.Integer, db.ForeignKey('tournaments.id'), nullable=False)
    order = db.Column(db.Integer, nullable=False)
    # group | performance | playoff
    type = db.Column(db.String(20), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    # pending | active | finished
    status = db.Column(db.String(20), nullable=False, default='pending')
    config = db.Column(db.JSON, nullable=False, default=dict)

    groups = db.relationship(
        'Group', backref='stage', lazy=True,
        cascade='all, delete-orphan', order_by='Group.name',
    )
    series_list = db.relationship(
        'Series', backref='stage', lazy=True,
        cascade='all, delete-orphan',
        order_by='Series.round, Series.position',
    )


class Group(db.Model):
    __tablename__ = 'groups'
    id = db.Column(db.Integer, primary_key=True)
    stage_id = db.Column(db.Integer, db.ForeignKey('stages.id'), nullable=False)
    name = db.Column(db.String(10), nullable=False)

    members = db.relationship(
        'GroupMember', backref='group', lazy=True,
        cascade='all, delete-orphan',
    )
    matches = db.relationship(
        'Match', backref='group', lazy=True,
        cascade='all, delete-orphan',
        order_by='Match.round, Match.id',
    )


class GroupMember(db.Model):
    __tablename__ = 'group_members'
    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey('groups.id'), nullable=False)
    participant_id = db.Column(db.Integer, db.ForeignKey('participants.id'), nullable=False)

    participant = db.relationship('Participant')


class Match(db.Model):
    __tablename__ = 'matches'
    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey('groups.id'), nullable=False)
    round = db.Column(db.Integer, nullable=False)
    home_id = db.Column(db.Integer, db.ForeignKey('participants.id'), nullable=False)
    away_id = db.Column(db.Integer, db.ForeignKey('participants.id'), nullable=False)
    home_score = db.Column(db.Integer, nullable=True)
    away_score = db.Column(db.Integer, nullable=True)
    # pending | finished
    status = db.Column(db.String(20), nullable=False, default='pending')

    home = db.relationship('Participant', foreign_keys=[home_id])
    away = db.relationship('Participant', foreign_keys=[away_id])


class Series(db.Model):
    __tablename__ = 'series'
    id = db.Column(db.Integer, primary_key=True)
    stage_id = db.Column(db.Integer, db.ForeignKey('stages.id'), nullable=False)
    round = db.Column(db.Integer, nullable=False)
    position = db.Column(db.Integer, nullable=False)
    p1_id = db.Column(db.Integer, db.ForeignKey('participants.id'), nullable=True)
    p2_id = db.Column(db.Integer, db.ForeignKey('participants.id'), nullable=True)
    wins_needed = db.Column(db.Integer, nullable=False, default=2)
    # pending | active | finished
    status = db.Column(db.String(20), nullable=False, default='pending')
    winner_id = db.Column(db.Integer, db.ForeignKey('participants.id'), nullable=True)

    p1 = db.relationship('Participant', foreign_keys=[p1_id])
    p2 = db.relationship('Participant', foreign_keys=[p2_id])
    winner = db.relationship('Participant', foreign_keys=[winner_id])
    games = db.relationship(
        'SeriesGame', backref='series', lazy=True,
        cascade='all, delete-orphan', order_by='SeriesGame.game_number',
    )

    @property
    def p1_wins(self):
        return sum(1 for g in self.games if g.p1_score > g.p2_score)

    @property
    def p2_wins(self):
        return sum(1 for g in self.games if g.p2_score > g.p1_score)


class SeriesGame(db.Model):
    __tablename__ = 'series_games'
    id = db.Column(db.Integer, primary_key=True)
    series_id = db.Column(db.Integer, db.ForeignKey('series.id'), nullable=False)
    game_number = db.Column(db.Integer, nullable=False)
    p1_score = db.Column(db.Integer, nullable=False)
    p2_score = db.Column(db.Integer, nullable=False)
