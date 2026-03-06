"""
Smart Bus Backend — Flask Application Entry Point
──────────────────────────────────────────────────
Start the server:
    python app.py                    (development)
    gunicorn -w 4 -b 0.0.0.0:5000 app:app   (production)
"""

import logging
import os
from flask import Flask
from flask_cors import CORS
from dotenv import load_dotenv
from routes.api_routes import routes_bp

# ── Load environment variables from .env ──────────────────────────────────
load_dotenv()

# ── Logging configuration ─────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s – %(message)s",
    handlers=[
        logging.StreamHandler(),                          # Console output
        logging.FileHandler("logs/backend.log"),          # File output
    ],
)
logger = logging.getLogger("app")


def create_app() -> Flask:
    """
    Application factory — creates and configures the Flask instance.
    Returns the configured Flask app object.
    """
    app = Flask(__name__)

    # ── CORS: allow requests from the web dashboard and mobile app ─────
    CORS(app, resources={r"/*": {"origins": "*"}})

    # ── Register blueprints ────────────────────────────────────────────
    app.register_blueprint(routes_bp)

    # ── Ensure logs directory exists ───────────────────────────────────
    os.makedirs("logs", exist_ok=True)
    os.makedirs("detected_plates", exist_ok=True)

    logger.info("Smart Bus Backend initialised successfully.")
    return app


# ── Create app instance ───────────────────────────────────────────────────
app = create_app()

# ── Run ───────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    host  = os.getenv("FLASK_HOST", "0.0.0.0")
    port  = int(os.getenv("FLASK_PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "true").lower() == "true"

    logger.info(f"Starting Flask server on {host}:{port} (debug={debug})")
    app.run(host=host, port=port, debug=debug)
