from flask import Flask, jsonify
from app.database import init_db
from flasgger import Swagger

def create_app():
    app = Flask(__name__)
    
    app.config['SWAGGER'] = {
        'title': 'Backend Assignment API',
        'uiversion': 3,
        "securityDefinitions": {
            "Bearer": {
                "type": "apiKey",
                "name": "Authorization",
                "in": "header"
            }
        }
    }
    Swagger(app)
    
    # Initialize DB (in a real app, you might want to run this through a CLI command)
    with app.app_context():
        try:
            init_db()
        except Exception as e:
            print(f"Failed to initialize DB: {e}")

    # Import routes
    from app.routes.auth_routes import bp as auth_bp
    from app.routes.device_routes import bp as device_bp
    from app.routes.favourite_routes import bp as favourite_bp
    from app.routes import bp as main_bp

    app.register_blueprint(main_bp, url_prefix='/')
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(device_bp, url_prefix='/devices')
    app.register_blueprint(favourite_bp, url_prefix='/favourites')

    @app.errorhandler(404)
    def not_found(e):
        return jsonify(error=str(e)), 404

    @app.errorhandler(500)
    def server_error(e):
        return jsonify(error="Internal server error"), 500

    return app
