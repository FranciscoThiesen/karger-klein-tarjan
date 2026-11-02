"""Independent, unpooled summary of two fully audited stream campaigns."""
import csv
import hashlib
import json
from fractions import Fraction as Q
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
METRICS = ('instructions_per_edge', 'cycles_per_edge', 'cycles_per_instruction',
           'cpu_ns_per_edge', 'wall_ns_per_edge', 'task_ns_per_edge',
           'cycles_per_cpu_ns', 'cycles_per_task_ns')
BOUND = {}


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def bind(p, expected=None):
    digest = sha(p)
    assert expected is None or digest == expected, p
    assert str(p) not in BOUND or BOUND[str(p)] == digest, p
    BOUND[str(p)] = digest
    return p


def csv_read(p):
    with bind(p).open(newline='') as stream:
        return list(csv.DictReader(stream))


def exact(row, metric): return Q(row[metric + '_exact'])


def put(row, name, value):
    row[name] = float(value)
    row[name + '_exact'] = str(value)


def write_csv(name, rows):
    with (HERE / name).open('x', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def bounds(rows, key):
    values = [exact(row, key) for row in rows if row[key + '_exact']]
    return f'{float(min(values)):.6f}–{float(max(values)):.6f}'


def identity(row): return row['family'], int(row['n']), int(row['graph_seed'])


tables = {}
audits = {}
for campaign in ('forward', 'reverse'):
    folder = BASE / ('audit-' + campaign + '01')
    audit = json.loads(bind(folder / 'AUDIT.json').read_text())
    assert audit['validation'] == 'pass' and audit['analysis_exports_compared'] is True
    assert audit['csv_cells_checked'] == 180096 and audit['campaign_order'] == campaign
    for name, digest in audit['output_sha256'].items():
        bind(folder / name, digest)
    audits[campaign] = audit
    tables[campaign] = {name: csv_read(folder / ('recomputed-' + name + '.csv'))
                        for name in ('calls', 'aggregates', 'comparisons', 'round_comparisons')}
    tables[campaign]['metadata'] = json.loads(bind(folder / 'recomputed-metadata.json').read_text())

forward = {identity(r): r for r in tables['forward']['metadata']}
reverse = {identity(r): r for r in tables['reverse']['metadata']}
assert len(forward) == 42 and forward.keys() == reverse.keys()
fields = ('family n m graph_seed raw_components active_components crossing_edges selected_count '
          'selected_fingerprint quotient_fingerprint input_fingerprint topology_fingerprint '
          'component_fingerprint degree_fingerprint max_edge_id map_checksum component_from_sum '
          'component_to_sum identity_evidence').split()
for key, row in forward.items():
    assert all(row[k] == reverse[key][k] for k in fields), key
    assert row['child_index'] + reverse[key]['child_index'] == 41, key
shared = audits['forward']['inputs_sha256'].keys() & audits['reverse']['inputs_sha256'].keys()
assert all(audits['forward']['inputs_sha256'][k] == audits['reverse']['inputs_sha256'][k] for k in shared)

endpoints, size_summary, controls = [], [], []
for campaign, data in tables.items():
    groups = {(r['family'], int(r['graph_seed']), r['kernel'], r['mode'], int(r['n'])): r
              for r in data['aggregates']}
    curves = sorted({k[:-1] for k in groups})
    assert len(curves) == 24
    for key in curves:
        for start in (16384, 262144):
            a, b = groups[key + (start,)], groups[key + (1048576,)]
            row = dict(campaign=campaign, family=key[0], graph_seed=key[1], kernel=key[2],
                       mode=key[3], start_n=start, end_n=1048576)
            for metric in METRICS:
                put(row, 'end_over_start_' + metric, exact(b, metric) / exact(a, metric))
            assert exact(row, 'end_over_start_cycles_per_edge') == (
                exact(row, 'end_over_start_instructions_per_edge') *
                exact(row, 'end_over_start_cycles_per_instruction'))
            endpoints.append(row)
    for n in (2**k for k in range(14, 21)):
        for kernel in ('map_only', 'stream'):
            for mode in ('dense', 'padded'):
                rows = [r for r in data['aggregates'] if int(r['n']) == n and
                        r['kernel'] == kernel and r['mode'] == mode]
                assert len(rows) == 6
                row = dict(campaign=campaign, n=n, kernel=kernel, mode=mode, cases=6)
                for metric in METRICS:
                    values = [exact(r, metric) for r in rows]
                    put(row, metric + '_min', min(values))
                    put(row, metric + '_max', max(values))
                size_summary.append(row)
    for r in data['comparisons']:
        if r['n'] == '1048576' and r['comparison'] == 'padded_over_dense' and r['candidate_kernel'] == 'stream':
            row = dict(campaign=campaign, family=r['family'], graph_seed=r['graph_seed'])
            for metric in METRICS:
                put(row, 'padded_over_dense_' + metric, exact(r, 'candidate_over_reference_' + metric))
            controls.append(row)

assert (len(endpoints), len(size_summary), len(controls)) == (96, 56, 12)
write_csv('endpoint-growth.csv', endpoints)
write_csv('size-summary.csv', size_summary)
write_csv('largest-stream-controls.csv', controls)

def contrast(row):
    return identity(row) + tuple(row[k] for k in ('comparison', 'reference_kernel', 'reference_mode', 'candidate_kernel', 'candidate_mode'))

paired = []
f = {contrast(r): r for r in tables['forward']['comparisons']}
r = {contrast(r): r for r in tables['reverse']['comparisons']}
assert len(f) == len(r) == 168 and f.keys() == r.keys()
for key in sorted(f):
    row = dict(zip(('family', 'n', 'graph_seed', 'comparison', 'reference_kernel', 'reference_mode', 'candidate_kernel', 'candidate_mode'), key))
    for metric in METRICS:
        a, b = exact(f[key], 'candidate_over_reference_' + metric), exact(r[key], 'candidate_over_reference_' + metric)
        put(row, 'forward_' + metric, a)
        put(row, 'reverse_' + metric, b)
        row['both_lower_' + metric] = a < 1 and b < 1
        row['both_higher_' + metric] = a > 1 and b > 1
    paired.append(row)
write_csv('paired-campaign-ratios.csv', paired)

lines = ['# Independent seven-size stream audit', '',
    'Both campaigns independently reproduce **180,096 CSV cells each**, all 840 calls (168 warmups and 672 measured), 168 coherent arm aggregates, 168 contrasts, 840 round contrasts and 42 metadata records. All 42 input/component/quotient/checksum identities agree across campaigns, and the outer launch indices are exact mirrors. The old 18 identities match their historical ledger; the 24 intermediate inputs retain their executed native oracles. Campaigns remain separate and unpooled.', '',
    'The mapped checksum has substantially larger 16K→1M cost growth than the sequential stream in both campaigns. Its dense cost is already close to its largest-size value by 256K. This finite-range shape is preserved without fitting an asymptotic class, declaring a cache capacity threshold, or deleting intermediate sizes.', '',
    '| Campaign | Dense kernel | Interval | I/edge growth | C/edge growth | CPU/edge growth | Wall/edge growth |',
    '| --- | --- | --- | ---: | ---: | ---: | ---: |']
for campaign in ('forward', 'reverse'):
    for kernel in ('map_only', 'stream'):
        for start in (16384, 262144):
            rows = [r for r in endpoints if r['campaign'] == campaign and r['kernel'] == kernel and r['mode'] == 'dense' and r['start_n'] == start]
            lines.append('| ' + ' | '.join([campaign, kernel, ('16K' if start == 16384 else '256K') + '→1M'] +
                         [bounds(rows, 'end_over_start_' + k) for k in ('instructions_per_edge', 'cycles_per_edge', 'cpu_ns_per_edge', 'wall_ns_per_edge')]) + ' |')
lines += ['', 'All six adjacent-size intervals, all kernels and both placements are retained in each audit’s size-growth.csv. The additional endpoint table contains both declared starts for every curve, including all instruction/CPI/rate metrics.', '',
          '| Campaign | Contrast | Mode | I ratio | C ratio | CPU ratio | Wall ratio | C / CPU / wall lower |',
          '| --- | --- | --- | ---: | ---: | ---: | ---: | --- |']
for campaign in ('forward', 'reverse'):
    for kind, kernel, mode in [('padded_over_dense', 'map_only', 'padded'), ('padded_over_dense', 'stream', 'padded'),
                               ('stream_over_map_only', 'stream', 'dense'), ('stream_over_map_only', 'stream', 'padded')]:
        rows = [r for r in tables[campaign]['comparisons'] if r['comparison'] == kind and r['candidate_kernel'] == kernel and r['candidate_mode'] == mode]
        counts = [sum(exact(r, 'candidate_over_reference_' + k) < 1 for r in rows) for k in ('cycles_per_edge', 'cpu_ns_per_edge', 'wall_ns_per_edge')]
        label = (kernel + ' padded/dense') if kind == 'padded_over_dense' else 'stream/map'
        lines.append('| ' + ' | '.join([campaign, label, mode] + [bounds(rows, 'candidate_over_reference_' + k)
                     for k in ('instructions_per_edge', 'cycles_per_edge', 'cpu_ns_per_edge', 'wall_ns_per_edge')] +
                     [' / '.join(str(x) + '/42' for x in counts)]) + ' |')
lines += ['', 'Largest-size duplicated sequential controls (padded/dense, all six cases):', '',
          '| Campaign | I ratio | CPI ratio | C ratio | CPU ratio | Wall ratio | Counted C/CPU-ns ratio |',
          '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
for campaign in ('forward', 'reverse'):
    rows = [r for r in controls if r['campaign'] == campaign]
    lines.append('| ' + ' | '.join([campaign] + [bounds(rows, 'padded_over_dense_' + k) for k in
                 ('instructions_per_edge', 'cycles_per_instruction', 'cycles_per_edge', 'cpu_ns_per_edge', 'wall_ns_per_edge', 'cycles_per_cpu_ns')]) + ' |')
lines += ['', 'The stream control reads identical decoded Edge values at the same timed address in its dense/padded modes; setup history differs. Its deviations from parity are retained, so it is a control against attributing every timing difference to a map demand load. The stream also executes a different instruction graph: the retained four-edge loops have 11 SIMD instructions versus 23 scalar instructions with eight map loads. Its speed cannot be subtracted as an isolated map latency. Predecoding is outside timing; this is not a whole-solver optimization result.', '',
          '| Campaign | All-call P-time share | System-time share | Counted cycles / CPU ns |',
          '| --- | ---: | ---: | ---: |']
for campaign in ('forward', 'reverse'):
    rows = tables[campaign]['calls']
    lines.append('| ' + ' | '.join([campaign] + [bounds(rows, k) for k in ('p_time_share', 'system_time_share', 'cycles_per_cpu_ns')]) + ' |')
lines += ['', 'These are descriptive ranges, not confidence intervals. The continuous guard passes its specified clock, deadline and ownership checks; it does not establish quietness, affinity, a particular cache/TLB cause, or constant frequency. Every warmup and measured round is retained. No measurements from the earlier dependency/address campaigns are pooled with these runs.', '',
          'Evidence: [forward audit](../audit-forward01/AUDIT.json), [reverse audit](../audit-reverse01/AUDIT.json), [all endpoints](endpoint-growth.csv), [all size ranges](size-summary.csv), [largest stream controls](largest-stream-controls.csv), [all paired campaign contrasts](paired-campaign-ratios.csv), [actual codegen review](../check01/INDEPENDENT_CODEGEN_REVIEW.md).', '']
(HERE / 'NOTE.md').write_text('\n'.join(lines))
for path, digest in BOUND.items():
    assert sha(Path(path)) == digest, path
outputs = ('NOTE.md', 'endpoint-growth.csv', 'size-summary.csv', 'largest-stream-controls.csv', 'paired-campaign-ratios.csv')
record = dict(schema='contraction_stream_two_campaign_audit_v1', validation='pass', no_pooling=True,
              matched_input_identities=42, mirrored_child_indices=42, shared_input_hashes_equal=len(shared),
              matched_contrasts=168, endpoint_rows=96, input_sha256=BOUND, source_sha256=sha(Path(__file__)),
              outputs_sha256={name: sha(HERE / name) for name in outputs})
(HERE / 'REVIEW.json').write_text(json.dumps(record, indent=2, sort_keys=True) + '\n')
print(json.dumps({'validation': 'pass', 'review_sha256': sha(HERE / 'REVIEW.json'), 'note_sha256': sha(HERE / 'NOTE.md')}))
