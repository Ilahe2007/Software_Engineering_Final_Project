"""Start the app.

Local development:   python src/run.py --dev
Docker / Render:     gunicorn run:app       (uses APP_ENV, production if not set)

Render gives the port in the PORT environment variable; locally it is 5000.
"""
import os
import sys

from app import create_app
from app.database import prepare_database

app = create_app("development" if "--dev" in sys.argv else None)

if __name__ == "__main__":
    prepare_database(app)
    # 0.0.0.0 is required inside a Docker container and on Render; on 127.0.0.1
    # nothing outside the container could reach the app.
    # Configuration is already resolved. Loading Compose's .env here would
    # change DATABASE_URL only for the debug reloader's child process.
    app.run(
        host="0.0.0.0",  # nosec B104
        port=int(os.environ.get("PORT", 5000)),
        load_dotenv=False,
    )
