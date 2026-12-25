"""
Entry point to start the Flask development server.

Run this file from the project root folder:
    python run.py
"""

import os
from app import create_app

# Build the Flask app using the factory function in app/__init__.py
app = create_app()


if __name__ == "__main__":
    # Read host and port from environment variables with beginner-friendly defaults
    host = os.getenv("FLASK_HOST", "127.0.0.1")
    port = int(os.getenv("FLASK_PORT", 5000))

    # Start the development server using the DEBUG setting from config.py
    app.run(host=host, port=port, debug=app.config["DEBUG"])
