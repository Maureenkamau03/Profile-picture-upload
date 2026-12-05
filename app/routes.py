import os
import secrets
from datetime import datetime
from urllib.parse import urlsplit

from flask import render_template, flash, redirect, url_for, request
from flask_login import current_user, login_user, logout_user, login_required
from PIL import Image

from app import app, db
from app.email import send_password_reset_email
from app.forms import (LoginForm, RegistrationForm, RequestResetPasswordForm,
                       ResetPasswordForm, ContactForm, EditProfileForm)
from app.models import User
from app.utils.decorators import redirect_if_authenticated


@app.before_request
def before_request():
    if current_user.is_authenticated:
        current_user.last_seen = datetime.utcnow()
        db.session.commit()


# ---------------------------------------------------------------------------
# Public pages
# ---------------------------------------------------------------------------

@app.route('/')
@app.route('/index')
def index():
    return render_template('index.html', title='Home')


@app.route('/contact', methods=['GET', 'POST'])
def contact():
    form = ContactForm()
    if form.validate_on_submit():
        flash('Thank you for reaching out!', 'success')
        return redirect(url_for('contact'))
    return render_template('contact.html', title='Contact', form=form)


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------

@app.route('/register', methods=['GET', 'POST'])
@redirect_if_authenticated
def register():
    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(username=form.username.data, email=form.email.data.lower())
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash('Congratulations, you are now registered! Please sign in.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html', title='Register', form=form)


@app.route('/login', methods=['GET', 'POST'])
@redirect_if_authenticated
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if user is None or not user.check_password(form.password.data):
            flash('Invalid email or password.', 'danger')
            return redirect(url_for('login'))
        login_user(user, remember=form.remember_me.data)
        next_page = request.args.get('next')
        # Only follow relative "next" URLs, never ones pointing to another site
        if not next_page or urlsplit(next_page).netloc != '':
            next_page = url_for('dashboard')
        return redirect(next_page)
    return render_template('login.html', title='Sign in', form=form)


@app.route('/logout')
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))


@app.route('/reset_password_request', methods=['GET', 'POST'])
@redirect_if_authenticated
def reset_password_request():
    form = RequestResetPasswordForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if user:
            send_password_reset_email(user)
        flash('Check your email for instructions to reset your password.', 'info')
        return redirect(url_for('login'))
    return render_template('request_password_reset.html',
                           title='Reset Password', form=form)


@app.route('/reset_password/<token>', methods=['GET', 'POST'])
@redirect_if_authenticated
def reset_password(token):
    user = User.verify_reset_password_token(token)
    if not user:
        return redirect(url_for('index'))
    form = ResetPasswordForm()
    if form.validate_on_submit():
        user.set_password(form.password.data)
        db.session.commit()
        flash('Your password has been reset.', 'success')
        return redirect(url_for('login'))
    return render_template('reset_password.html', title='Reset Password', form=form)


# ---------------------------------------------------------------------------
# Dashboard and profile
# ---------------------------------------------------------------------------

@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html', title='Dashboard')


@app.route('/user/<username>')
@login_required
def user(username):
    user = User.query.filter_by(username=username).first_or_404()
    return render_template('profile.html', title='Profile', user=user)


def save_profile_picture(form_picture):
    '''Resize an uploaded photo, save it with a random name and return that name.'''
    # 1. Never trust the uploaded filename: build our own random one,
    #    keeping only the (already validated) extension.
    _, ext = os.path.splitext(form_picture.filename)
    filename = secrets.token_hex(8) + ext.lower()
    path = os.path.join(app.config['PROFILE_PICS_FOLDER'], filename)

    # 2. Shrink the image so we never store huge photos.
    image = Image.open(form_picture)
    image.thumbnail(app.config['PROFILE_PIC_SIZE'])

    # 3. Save it to app/static/img/profile_pics/
    os.makedirs(app.config['PROFILE_PICS_FOLDER'], exist_ok=True)
    image.save(path)
    return filename


def delete_profile_picture(filename):
    '''Remove an old uploaded photo from disk, if there is one.'''
    if filename:
        path = os.path.join(app.config['PROFILE_PICS_FOLDER'], filename)
        if os.path.exists(path):
            os.remove(path)


@app.route('/edit_profile', methods=['GET', 'POST'])
@login_required
def edit_profile():
    form = EditProfileForm(current_user.username)
    if form.validate_on_submit():
        if form.photo.data:
            old_picture = current_user.profile_pic
            current_user.profile_pic = save_profile_picture(form.photo.data)
            delete_profile_picture(old_picture)
        current_user.username = form.username.data
        current_user.first_name = form.first_name.data
        current_user.last_name = form.last_name.data
        current_user.bio = form.bio.data
        current_user.website = form.website.data
        current_user.location = form.location.data
        db.session.commit()
        flash('Your changes have been saved.', 'success')
        return redirect(url_for('user', username=current_user.username))
    elif request.method == 'GET':
        # Pre-fill the form with the current values
        form.username.data = current_user.username
        form.first_name.data = current_user.first_name
        form.last_name.data = current_user.last_name
        form.bio.data = current_user.bio
        form.website.data = current_user.website
        form.location.data = current_user.location
    return render_template('edit_profile.html', title='Edit Profile', form=form)


@app.route('/remove_photo', methods=['POST'])
@login_required
def remove_photo():
    delete_profile_picture(current_user.profile_pic)
    current_user.profile_pic = None
    db.session.commit()
    flash('Your photo was removed. Your Gravatar is shown instead.', 'info')
    return redirect(url_for('edit_profile'))
