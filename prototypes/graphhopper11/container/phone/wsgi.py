"""Loaded by the dedicated Unix-socket-only phone container, never production."""
from prototypes.graphhopper11.container.phone.app import load_app

app = load_app()
