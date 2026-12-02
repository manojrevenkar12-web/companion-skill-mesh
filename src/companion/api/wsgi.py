"""WSGI entry point for gunicorn."""

from companion.api.app import create_app

app = create_app()
