from flask import Flask


def create_app(config_name='default'):
    """Application factory."""
    app = Flask(__name__, static_folder='static', template_folder='templates')

    # Load configuration
    from config.settings import config
    app.config.from_object(config[config_name])

    # Register blueprints
    from app.routes.main import main_bp
    from app.routes.appserver import appserver_bp
    from app.routes.webserver import webserver_bp
    from app.routes.backup import backup_bp
    from app.routes.fixpack import fixpack_bp
    from app.routes.logs import logs_bp
    from app.routes.certificate import certificate_bp
    from app.routes.api import api_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(appserver_bp, url_prefix='/appserver')
    app.register_blueprint(webserver_bp, url_prefix='/webserver')
    app.register_blueprint(backup_bp, url_prefix='/backup')
    app.register_blueprint(fixpack_bp, url_prefix='/fixpack')
    app.register_blueprint(logs_bp, url_prefix='/logs')
    app.register_blueprint(certificate_bp, url_prefix='/certificate')
    app.register_blueprint(api_bp, url_prefix='/api')

    return app
