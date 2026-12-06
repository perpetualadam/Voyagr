"""Run a bounded LOCAL socket + Chromium check and always stop its own container."""
import argparse
import json
from pathlib import Path

from prototypes.graphhopper11.container.phone.smoke import run
from prototypes.graphhopper11.container.phone.browser import run as browser_run
from prototypes.graphhopper11.container.phone.local_docker import docker


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image',required=True)
    parser.add_argument('--jar',type=Path,required=True)
    parser.add_argument('--workspace',type=Path,required=True)
    args=parser.parse_args()
    result=run(args.image,args.jar,args.workspace,keep=True)
    try:
        browser=browser_run(result['container'],Path(__file__).parents[2]/'phone-package-acceptance.cjs')
        print(json.dumps({'socket':result,'browser':browser,'production_migration':'NO_GO'},indent=2))
    finally:
        docker(['stop','--time=10',result['container']],timeout=30)
        docker(['rm',result['container']])


if __name__=='__main__':
    main()
