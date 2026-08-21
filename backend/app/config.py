"""
Application configuration, read entirely from environment variables.

Nothing here is a secret by itself -- COGNODB_URI, COGNODB_USER and
COGNODB_PASSWORD are supplied at runtime (via a .env file locally, or via
your hosting provider's environment variable settings in production) and
are never committed to the repository. See ../.env.example.
"""

import os

from dotenv import load_dotenv

load_dotenv()  # no-op in production if there's no .env file; harmless

COGNODB_URI = os.environ.get("COGNODB_URI", "")
COGNODB_USER = os.environ.get("COGNODB_USER", "cognodb")
COGNODB_PASSWORD = os.environ.get("COGNODB_PASSWORD", "")

# Comma-separated list of origins allowed to call this API, e.g.
# "https://my-frontend.vercel.app,http://localhost:5173"
CORS_ORIGINS = [
    o.strip() for o in os.environ.get("CORS_ORIGINS", "*").split(",") if o.strip()
]

MAX_TRAVERSAL_DEPTH = 5
