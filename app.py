"""
Flask application entry point with integrated service layer.
"""

from flask import Flask
from dotenv import load_dotenv
from os import environ
import logging

# Import configurations
from config import FlaskConfig, LoggingConfig

# Import database connection management
from database_connection import close_all_db_connections

# Import route blueprints
from routes.units import units_bp
from routes.contacts import contacts_bp
from routes.mail import mail_bp
from routes.attendees import attendees_bp

# Configure logging
logging.basicConfig(
    level=getattr(logging, LoggingConfig.LOG_LEVEL),
    format=LoggingConfig.LOG_FORMAT,
    handlers=[
        logging.FileHandler(LoggingConfig.LOG_FILE),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)
app.secret_key = FlaskConfig.SECRET_KEY
app.config['JSON_AS_ASCII'] = FlaskConfig.JSON_AS_ASCII
app.config['MAX_CONTENT_LENGTH'] = FlaskConfig.MAX_CONTENT_LENGTH

# Register blueprints
app.register_blueprint(units_bp)
app.register_blueprint(contacts_bp)
app.register_blueprint(mail_bp)
app.register_blueprint(attendees_bp)

# Cleanup database connections on shutdown
@app.teardown_appcontext
def cleanup(exception=None):
    """Clean up database connections when app context is torn down."""
    try:
        close_all_db_connections()
    except Exception as e:
        logger.error(f"Error closing database connections: {e}")

# Global error handlers
@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return {"error": "Resource not found"}, 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    logger.error(f"Internal server error: {error}")
    return {"error": "Internal server error"}, 500

# Health check endpoint
@app.route("/health")
def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "message": "Service is running"}, 200

# Test endpoint
@app.route("/test")
def test_me():
    """Test endpoint to verify app is running."""
    return "yayyy", 200

if __name__ == "__main__":
    logger.info(f"Starting Flask app on {FlaskConfig.HOST}:{FlaskConfig.PORT}")
    logger.info(f"Debug mode: {FlaskConfig.DEBUG}")
    
    app.run(
        host=FlaskConfig.HOST,
        port=FlaskConfig.PORT,
        debug=FlaskConfig.DEBUG
    )