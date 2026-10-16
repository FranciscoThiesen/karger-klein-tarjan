#!/usr/bin/env python3
"""Read-only phase rates joined to the completed, identical-work screen."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

IDENTITY = ('family', 'n', 'graph_seed', 'sampling_seed', 'm',
            'input_fingerprint', 'topology_fingerprint', 'N')
DENOMINATORS = {
    'minimum_scan': ('contraction_edges', 'minimum-loop input edge'),
    'contraction': ('contraction_edges', 'contraction input edge'),
    'query_gather': ('lca_queries', 'verifier query edge'),
    'mark_scatter': ('lca_queries', 'verifier query edge'),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_table(folder, name, bound):
    metadata_path = folder / 'analysis.json'
    metadata = json.loads(metadata_path.read_text())
    path = folder / name
    digest = sha(path)
    if metadata['output_sha256'][name] != digest:
        raise ValueError('Analysis table changed: ' + str(path))
    bound[str(path.resolve())] = digest
    bound[str(metadata_path.resolve())] = sha(metadata_path)
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--phase', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    bound = {str(Path(__file__).resolve()): sha(Path(__file__))}
    work = {}
    for row in read_table(args.work, 'work.csv', bound):
        key = tuple(row[k] for k in IDENTITY) + (row['counter'],)
        if key in work or row['policies_equal'] != 'True' or row['all_repetitions_equal'] != 'True':
            raise ValueError('Non-identical or duplicate work')
        work[key] = int(row['common_value'])
    points = []
    curves = {}
    for row in read_table(args.phase, 'phase_times.csv', bound):
        if row['phase'] not in DENOMINATORS:
            continue
        counter, unit = DENOMINATORS[row['phase']]
        events = work[tuple(row[k] for k in IDENTITY) + (counter,)]
        if events <= 0:
            raise ValueError('Empty rate denominator')
        point = dict(row, counter=counter, counted_events=events, denominator_unit=unit,
                     median_ns_per_event=float(row['median_ns']) / events,
                     minimum_ns_per_event=float(row['minimum_ns']) / events,
                     maximum_ns_per_event=float(row['maximum_ns']) / events)
        points.append(point)
        key = (row['family'], row['graph_seed'], row['sampling_seed'], row['policy'], row['phase'])
        curve = curves.setdefault(key, {})
        if int(row['n']) in curve:
            raise ValueError('Duplicate phase point')
        curve[int(row['n'])] = point
    if len(points) != 192 or len(curves) != 48:
        raise ValueError('Incomplete phase-rate matrix')
    growth = []
    for key, curve in curves.items():
        if set(curve) != {1024, 16384, 262144, 1048576}:
            raise ValueError('Missing screen size')
        last = curve[1048576]
        for start in (1024, 16384):
            first = curve[start]
            growth.append(dict(zip(('family', 'graph_seed', 'sampling_seed', 'policy', 'phase'), key),
                               first_n=start, last_n=1048576, counter=last['counter'],
                               first_median_ns_per_event=first['median_ns_per_event'],
                               last_median_ns_per_event=last['median_ns_per_event'],
                               rate_growth=last['median_ns_per_event'] / first['median_ns_per_event']))
    args.output.mkdir(parents=True, exist_ok=False)
    for name, rows in (('points.csv', points), ('growth.csv', growth)):
        with (args.output / name).open('x', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    record = dict(schema='kkt_packed_phase_rates_v1', validation='pass', native_execution=False,
                  points=len(points), growth_rows=len(growth), input_sha256=bound,
                  output_sha256={name: sha(args.output / name) for name in ('points.csv', 'growth.csv')},
                  interpretation='Diagnostic exclusive elapsed phases, not uninstrumented CPU. '
                  'Contraction uses all input edges as a scale denominator, not an exact count '
                  'of operations in that mixed phase. Gather/scatter normalize by verifier query '
                  'edges; they do not isolate LCA, request registration or individual lookups. '
                  'All four sizes retained; both 1K and 16K starting endpoints exported. '
                  'No asymptotic fit or hardware attribution is inferred.')
    (args.output / 'analysis.json').write_text(json.dumps(record, indent=2) + '\n')
    print('PASS 192 phase-rate points / 96 endpoint comparisons')


if __name__ == '__main__':
    main()
