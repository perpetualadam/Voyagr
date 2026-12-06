"""Fetch only hash-locked CPython 3.11 binary dependencies for the local phone image."""
import argparse
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    subprocess.run([sys.executable, '-m', 'pip', 'download', '--require-hashes',
        '--only-binary=:all:', '--python-version', '311', '--implementation', 'cp',
        '--abi', 'cp311', '--platform', 'manylinux_2_28_x86_64', '--platform', 'manylinux2014_x86_64',
        '--dest', str(args.output), '-r', str(Path(__file__).with_name('requirements.lock'))], check=True)


if __name__ == '__main__':
    main()
