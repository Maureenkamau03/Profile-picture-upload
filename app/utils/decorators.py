from functools import wraps

from flask import redirect, url_for, flash
from flask_login import current_user


def redirect_if_authenticated(view_func):
    '''Send signed-in users away from pages like login and register.'''
    @wraps(view_func)
    def wrapper(*args, **kwargs):
        if current_user.is_authenticated:
            return redirect(url_for('dashboard'))
        return view_func(*args, **kwargs)
    return wrapper
