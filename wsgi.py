"""Production entry point (used by the Dockerfile / gunicorn)."""
import os

from mawid import create_app
from mawid.db import init_db

app = create_app()

with app.app_context():
    if not os.path.exists(app.config["DATABASE"]):
        init_db(seed=os.environ.get("MAWID_SEED", "1") == "1")
