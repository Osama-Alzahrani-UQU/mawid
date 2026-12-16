"""Start the Mawid prototype.

    python run.py                 # full system (Sprint 3 build) on http://127.0.0.1:5000
    MAWID_SPRINT=1 python run.py  # run the Sprint 1 increment only

The database is (re)created with demo data on first start.
"""
import os

from mawid import create_app
from mawid.db import init_db

app = create_app()

if __name__ == "__main__":
    with app.app_context():
        if os.environ.get("MAWID_RESET", "1") == "1" or not os.path.exists(app.config["DATABASE"]):
            init_db(seed=True)
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="127.0.0.1", port=port, debug=False)
