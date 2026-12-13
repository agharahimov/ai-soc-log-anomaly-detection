"""Serve the browser suite with a fresh SQLite database."""
import os
from tempfile import TemporaryDirectory

import uvicorn

if __name__ == "__main__":
    with TemporaryDirectory(prefix="soc-browser-") as directory:
        os.environ["SOC_DATABASE_URL"] = f"sqlite:///{directory}/browser.db"
        uvicorn.run("app.main:app", host="127.0.0.1", port=18200)
