"""Build both native Windows launchers. Run with a directory for compiled files."""
import argparse
from pathlib import Path
import subprocess

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('--zig', default='zig')
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    source = Path(__file__).resolve().parent / 'launch.c'
    for target, name in [('x86_64', 'x64'), ('aarch64', 'arm64')]:
        subprocess.run([args.zig, 'cc', '-target', target+'-windows-gnu',
                        '-municode', '-Os', '-s', '-Wall', '-Wextra', '-Werror',
                        '-lbcrypt', '-ladvapi32', '-o', str(out / ('launch-'+name+'.exe')),
                        str(source)], check=True)

if __name__ == '__main__':
    main()
