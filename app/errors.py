from flask import render_template, flash, redirect, request, url_for

from app import app, db


@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404


@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500


@app.errorhandler(413)
def file_too_large(error):
    # Raised by Flask when an upload is bigger than MAX_CONTENT_LENGTH
    flash('That file is too large. The maximum size is 2 MB.', 'danger')
    return redirect(request.referrer or url_for('index'))
