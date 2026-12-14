from flask import Flask
from flask_bootstrap import Bootstrap
from flask_mail import Mail
from flask_moment import Moment
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_pagedown import PageDown
from config import config

import os
import sentry_sdk
from sentry_sdk.integrations.flask import FlaskIntegration

from flask import request
from flask_login import current_user

bootstrap = Bootstrap()
mail = Mail()
moment = Moment()
db = SQLAlchemy()
pagedown = PageDown()

login_manager = LoginManager()
login_manager.login_view = 'auth.login'


def create_app(config_name):
    sentry_dsn = os.getenv('SENTRY_DSN')

    if sentry_dsn:
        sentry_sdk.init(
            dsn=sentry_dsn,
            integrations=[FlaskIntegration()],
            traces_sample_rate=1.0,
            environment='lab',
            send_default_pii=False
        )

    app = Flask(__name__)
    app.config.from_object(config[config_name])
    config[config_name].init_app(app)

    bootstrap.init_app(app)
    mail.init_app(app)
    moment.init_app(app)
    db.init_app(app)
    login_manager.init_app(app)
    pagedown.init_app(app)

    if app.config['SSL_REDIRECT']:
        from flask_sslify import SSLify
        sslify = SSLify(app)

    from .main import main as main_blueprint
    app.register_blueprint(main_blueprint)

    from .auth import auth as auth_blueprint
    app.register_blueprint(auth_blueprint, url_prefix='/auth')

    from .api import api as api_blueprint
    app.register_blueprint(api_blueprint, url_prefix='/api/v1')

    if os.getenv('ENABLE_SENTRY_LAB_ROUTES') == '1':

        @app.route('/sentry-keyerror')
        def trigger_key_error():
            data = {}
            return data['username']

        @app.route('/sentry-valueerror')
        def trigger_value_error():
            return str(int('invalid-number'))

        @app.route('/sentry-typeerror')
        def trigger_type_error():
            return None + 10

        @app.route('/sentry-attributeerror')
        def trigger_attribute_error():
            user = None
            return user.username

    @app.before_request
    def add_sentry_context():
        sentry_sdk.set_tag('version', 'v1.0-lab10')
        if current_user.is_authenticated:
            sentry_sdk.set_user({
                'id': str(current_user.get_id())
            })
        else:
            sentry_sdk.set_user(None)

        sentry_sdk.add_breadcrumb(
            category='navigation',
            message=f'Accessing {request.path}',
            level='info'
        )
    return app
