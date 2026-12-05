from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from flask_mail import Mail
from flask_moment import Moment

from config import Config

app = Flask(__name__)
app.config.from_object(Config)

db = SQLAlchemy(app)
migrate = Migrate(app, db)
login = LoginManager(app)
login.login_view = 'login'
login.login_message_category = 'warning'
mail = Mail(app)
moment = Moment(app)

# Imported at the bottom to avoid circular imports: these modules
# import `app` and `db` from this file.
from app import routes, models, errors  # noqa: E402,F401
