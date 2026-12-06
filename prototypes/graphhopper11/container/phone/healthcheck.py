"""Authenticated private socket health; no coordinates, secret or route printed."""
import base64
from pathlib import Path
from prototypes.graphhopper11.container.healthcheck import UnixConnection


def main():
    password = Path('/run/secrets/gh11-password').read_text().strip()
    connection = UnixConnection('localhost', timeout=5)
    try:
        connection.request('GET', '/api/prototype/regional/context', headers={
            'Authorization': 'Basic ' + base64.b64encode(('prototype:' + password).encode()).decode()})
        response = connection.getresponse()
        response.read(16384)
        if response.status != 200:
            raise SystemExit(1)
    finally:
        connection.close()


if __name__ == '__main__':
    main()
