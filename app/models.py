from datetime import datetime
from hashlib import md5
from time import time

import jwt
from flask import url_for
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from app import app, db, login


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, index=True, nullable=False)
    email = db.Column(db.String(120), unique=True, index=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Profile fields
    first_name = db.Column(db.String(64))
    last_name = db.Column(db.String(64))
    bio = db.Column(db.String(300))
    website = db.Column(db.String(200))
    location = db.Column(db.String(100))
    profile_pic = db.Column(db.String(64))   # filename only; None = use Gravatar
    last_seen = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return '<User {}>'.format(self.username)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def full_name(self):
        return ' '.join(n for n in (self.first_name, self.last_name) if n)

    def avatar(self, size=128):
        # 1. An uploaded photo wins
        if self.profile_pic:
            return url_for('static', filename='img/profile_pics/' + self.profile_pic)
        # 2. Otherwise fall back to Gravatar
        digest = md5(self.email.lower().encode('utf-8')).hexdigest()
        return 'https://www.gravatar.com/avatar/{}?d=identicon&s={}'.format(digest, size)

    def get_reset_password_token(self, expires_in=600):
        return jwt.encode(
            {'reset_password': self.id, 'exp': time() + expires_in},
            app.config['SECRET_KEY'], algorithm='HS256')

    @staticmethod
    def verify_reset_password_token(token):
        try:
            id = jwt.decode(token, app.config['SECRET_KEY'],
                            algorithms=['HS256'])['reset_password']
        except Exception:
            return None
        return User.query.get(id)


@login.user_loader
def load_user(id):
    # A stale or tampered session cookie can hold a non-numeric id;
    # treat it as "not logged in" instead of crashing.
    try:
        return User.query.get(int(id))
    except (TypeError, ValueError):
        return None
