#!/usr/bin/env python3
"""Write exact recovery commands and literal pass schedules; launch nothing."""
import argparse
from pathlib import Path
from run import canonical, prepare, schedule, write

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--build-dir',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();out=canonical(a.output)
    out.mkdir(parents=True,exist_ok=False)
    write(out/'commands.json',prepare(canonical(a.build_dir)))
    for i in (1,2):write(out/f'schedule{i:02d}.json',schedule(i))
    print(out/'commands.json')

if __name__=='__main__':main()
