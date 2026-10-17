#!/usr/bin/env python3
"""One scientific figure: measured prefix time/N and logical work/N, each scaled at 16K."""
import argparse
import csv
from fractions import Fraction
import hashlib
import importlib.util
import io
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
GOOGLE_PACKAGE = Path('/Users/random_person/Desktop/kkt-prefix-label-depth/benchmark/prefix_label_depth')
GOOGLE_SOURCES = {
    'plot_google.py': '464b284a022bbb568c39232f7eb8d34611570ea59dca946ceeb17e769c99a38a',
    'review_google_arithmetic.py': '27b46116641b018e0f784e8ef865c2198d1a5565449a8fc3b1e9ee5f0b906696',
    'google.py': 'd66e445b9a0c009a2ff40bb9d4329221bbb0c24ffd70102289e617fce57c466c',
}
WORK_MANIFEST_SHA = '4fe3627476f7ba3196758530350876c893336289c2ca83422f624b595bbff49b'
FAMILIES = ('leaf_hierarchy4', 'leaf_shuffled4', 'gnm_random')
LABELS = ('Ordered hierarchy', 'Shuffled hierarchy', 'Random graph')
SEEDS = (19000013, 19000043)
ORDERS = ('ascending', 'descending')
CLOCKS = ('wall_ns', 'cpu_ns')
SIZES = tuple(2**k for k in range(10, 21))
FIELDS = ('kkt_edges', 'contraction_edge_visits', 'contraction_vertices',
    'kkt_edge_visits', 'verifier_queries', 'path_binary_search_steps',
    'lca_sparse_cells', 'lca_block_scan_visits', 'initialized_slots',
    'edge_materializations', 'work_proxy')


def need(ok, message):
    if not ok:
        raise RuntimeError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def merge(proof, values):
    for name, digest in values.items():
        need(name not in proof or proof[name] == digest, 'conflicting input binding: '+name)
        proof[name] = digest


def read(path, proof, expected=None):
    path = Path(path).resolve()
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    need(expected is None or digest == expected, 'changed bound input: '+str(path))
    merge(proof, {str(path): digest})
    return data.decode()


def strict_json(text):
    def pairs(items):
        out = {}
        for key, value in items:
            need(key not in out, 'duplicate JSON key')
            out[key] = value
        return out
    def bad(value):
        raise RuntimeError('nonfinite JSON: '+value)
    return json.loads(text, object_pairs_hook=pairs, parse_constant=bad)


def csv_rows(text):
    reader = csv.DictReader(io.StringIO(text, newline=''))
    need(reader.fieldnames and len(reader.fieldnames) == len(set(reader.fieldnames)), 'CSV header')
    rows = list(reader)
    need(all(None not in row and None not in row.values() for row in rows), 'CSV row width')
    return rows


def integer(text):
    value = int(text)
    need(str(value) == text and 0 <= value < 2**64, 'noncanonical uint64 CSV integer')
    return value


def load_work(path, proof):
    path = path.resolve()
    info = strict_json(read(path, proof, WORK_MANIFEST_SHA))
    need(info['schema'] == 'kkt_prefix_selected_work_scaling_v1' and info['validation'] == 'pass'
         and info['native_executed'] is False and info['timing_analysis'] is False
         and info['raw_rows'] == 264 and info['allpoints_rows'] == 1452,
         'work audit is incomplete')
    # This is the exact completed small audit, not a new full build/gate replay.
    for name, digest in info['input_sha256'].items():
        read(name, proof, digest)
    for name, digest in info['output_sha256'].items():
        read(path.parent/name, proof, digest)
    table_path = path.parent/'allpoints.csv'
    rows = csv_rows(read(table_path, proof, info['output_sha256']['allpoints.csv']))
    expected = {(f, g, p, field, n) for f in FAMILIES for g in SEEDS
                for p in ('reference', 'prefix') for field in FIELDS for n in SIZES}
    indexed = {}
    fingerprints = {}
    for row in rows:
        key = (row['family'], integer(row['graph_seed']), row['policy'], row['field'], integer(row['n']))
        need(key in expected and key not in indexed, 'work table missing/duplicate/foreign point')
        n, m, N, count = (integer(row[k]) for k in ('n', 'm', 'N', 'count'))
        need(m == n*(16 if row['family'] == 'gnm_random' else 32) and N == n+m
             and integer(row['sampling_seed']) == 3001 and integer(row['matched_calls']) == 2,
             'work dimensions or call identity')
        rate = Fraction(count, N)
        need(Fraction(row['count_per_N_exact']) == rate, 'work normalized fraction')
        need(row['raw_sha256'] == info['input_sha256'].get(row['raw']), 'work raw-source binding')
        fp = (m, N, integer(row['input_fingerprint']), integer(row['topology_fingerprint']))
        identity = (key[0], key[1], n)
        need(identity not in fingerprints or fingerprints[identity] == fp, 'work fingerprint disagrees')
        fingerprints[identity] = fp
        indexed[key] = dict(count=count, rate=rate, fp=fp, raw=row['raw'], raw_sha256=row['raw_sha256'])
    need(set(indexed) == expected and len(rows) == 1452 and len(fingerprints) == 66,
         'incomplete work matrix')
    return indexed, fingerprints, table_path, info


def plotted_rows(times, work, fingerprints, time_source, work_source, proof):
    expected = {(f, g, o, p, c, n) for f in FAMILIES for g in SEEDS for o in ORDERS
                for p in ('reference', 'prefix') for c in CLOCKS for n in SIZES}
    indexed = {}
    for row in times:
        key = (row['family'], integer(row['graph_seed']), row['size_order'], row['policy'], row['clock'], integer(row['n']))
        need(key in expected and key not in indexed, 'Google times missing/duplicate/foreign point')
        fp = tuple(integer(row[k]) for k in ('m', 'N', 'input_fingerprint', 'topology_fingerprint'))
        need(fp == fingerprints[key[0], key[1], key[-1]] and fp[1] == key[-1]+fp[0]
             and integer(row['sampling_seed']) == 3001 and integer(row['observations']) == 6,
             'Google/work dimensions, fingerprints, or six-call identity mismatch')
        median = Fraction(row['median_ns'])
        need(median > 0, 'nonpositive native median')
        indexed[key] = dict(value=median, rate=median/fp[1], fp=fp)
    need(set(indexed) == expected and len(times) == 528, 'complete two-policy Google table required')
    out = []
    for f in FAMILIES:
        for clock in CLOCKS:
            for g in SEEDS:
                for order in (*ORDERS, 'work-count-series'):
                    timing = order != 'work-count-series'
                    def point(n):
                        if timing:
                            return indexed[f, g, order, 'prefix', clock, n]
                        item = work[f, g, 'prefix', 'work_proxy', n]
                        return dict(value=Fraction(item['count']), rate=item['rate'], fp=item['fp'])
                    anchor = point(16384)
                    need(anchor['rate'] > 0, 'zero normalization anchor')
                    source = time_source if timing else work_source
                    for n in SIZES:
                        value = point(n)
                        normalized = value['rate']/anchor['rate']
                        need(math.isfinite(float(normalized)) and normalized > 0, 'invalid plotted rate')
                        m, N, input_fp, topology_fp = value['fp']
                        out.append(dict(family=f, graph_seed=g, sampling_seed=3001, policy='prefix',
                            panel_clock=clock, kind='native_timing' if timing else 'logical_work_proxy',
                            size_order=order, n=n, m=m, N=N, input_fingerprint=input_fp,
                            topology_fingerprint=topology_fp, value_exact=str(value['value']),
                            value_units='nanoseconds' if timing else 'overlapping_logical_events',
                            value_per_N_exact=str(value['rate']), anchor_n=16384,
                            anchor_N=anchor['fp'][1], anchor_per_N_exact=str(anchor['rate']),
                            normalized_exact=str(normalized), normalized=float(normalized),
                            timed_calls=6 if timing else 1, matched_work_calls=0 if timing else 2,
                            source=str(source), source_sha256=proof[str(source)]))
    need(len(out) == 396, 'complete plotted matrix required')
    return out


def render(rows, output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
        'axes.spines.top': False, 'axes.spines.right': False,
        'figure.facecolor': '#fcfbf8', 'axes.facecolor': '#fcfbf8', 'savefig.facecolor': '#fcfbf8',
        'text.color': '#24303a', 'axes.labelcolor': '#24303a', 'svg.hashsalt': 'kkt-work-vs-time'})
    colors = ('#286b9b', '#bf762c')
    work_styles = (('#555d63', '-.', 's'), ('#92999d', ':', 'D'))
    fig, axes = plt.subplots(3, 2, figsize=(13.2, 12.0), sharey='row')
    fig.suptitle('Does measured cost grow faster than counted work?', x=.09, y=.97,
                 ha='left', va='top', fontsize=20, weight='semibold')
    fig.text(.09, .925, 'Prefix KKT · each curve divided by its own value at n = 16,384 · N = n + m',
             va='top', fontsize=10.5, color='#58636b')
    fig.subplots_adjust(left=.10, right=.97, top=.865, bottom=.235, hspace=.42, wspace=.16)
    for fi, family in enumerate(FAMILIES):
        maximum = max(float(Fraction(r['normalized_exact'])) for r in rows if r['family'] == family)
        for ci, clock in enumerate(CLOCKS):
            ax = axes[fi, ci]
            for gi, g in enumerate(SEEDS):
                for order, style in zip(ORDERS, ('-', '--')):
                    selected = [r for r in rows if r['family'] == family and r['panel_clock'] == clock
                                and r['graph_seed'] == g and r['size_order'] == order]
                    need(tuple(r['n'] for r in selected) == SIZES, 'missing plotted timing line')
                    ax.plot(SIZES, [r['normalized'] for r in selected], color=colors[gi],
                            ls=style, marker='o', ms=3.2, lw=1.8, zorder=3)
                selected = [r for r in rows if r['family'] == family and r['panel_clock'] == clock
                            and r['graph_seed'] == g and r['kind'] == 'logical_work_proxy']
                need(tuple(r['n'] for r in selected) == SIZES, 'missing plotted work line')
                color, style, marker = work_styles[gi]
                ax.plot(SIZES, [r['normalized'] for r in selected], color=color, ls=style,
                        marker=marker, ms=3.6, lw=1.5, markerfacecolor='#fcfbf8', zorder=4)
            ax.axhline(1, color='#b6afa3', lw=.8, zorder=1)
            ax.set_ylim(0, max(1, maximum)*1.08)
            ax.set_xscale('log', base=2)
            ax.set_xticks((1024,4096,16384,65536,262144,1048576), ('1K','4K','16K','64K','256K','1M'))
            ax.set_xlim(1024/1.13,1048576*1.13)
            ax.set_xlabel('Vertices n'); ax.grid(alpha=.15, linewidth=.7)
            if ci == 0:
                ax.set_ylabel(LABELS[fi]+'\nRelative rate (16K = 1)')
            if fi == 0:
                ax.set_title('Elapsed solver time' if clock == 'wall_ns' else 'Process CPU solver time',
                             loc='left', fontsize=12, pad=12)
    handles = [Line2D([0],[0], color=colors[gi], ls=style, marker='o', ms=3.5,
                    label='Timing G'+str(gi+1)+' · '+order)
               for gi in range(2) for order,style in zip(ORDERS, ('-','--'))]
    handles += [Line2D([0],[0],color=color,ls=style,marker=marker,markerfacecolor='#fcfbf8',ms=4,
                      label='Logical proxy G'+str(gi+1))
                for gi,(color,style,marker) in enumerate(work_styles)]
    fig.legend(handles=handles, loc='lower center', bbox_to_anchor=(.535,.142),
               ncol=3, frameon=False, fontsize=9.5)
    fig.text(.535,.035,
        'Timing: medians of six calls nested within each separate process curve; both seeds/orders and every size remain visible.\n'
        'Work: the same seeded graphs, one matched deterministic count series per seed, repeated in both clock panels.\n'
        'The proxy sums overlapping logical events, not instructions or bytes. Lines are not confidence intervals or fitted models.\n'
        'Separate axes per family retain all anomalies; the two clock panels share their family’s y scale. This is finite-range evidence.',
        ha='center', va='bottom', fontsize=9.0, linespacing=1.5)
    for suffix in ('png','svg'):
        fig.savefig(output/('work-vs-time.'+suffix), dpi=180)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('google-capture','google-analysis','google-adjacent','work-manifest','output'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve(); output.mkdir(parents=True, exist_ok=False)
    proof = {}; status = dict(schema='kkt_prefix_work_vs_time_figure_v1', validation='running',
        native_execution=False, new_time_fit_performed=False, visual_qa='pending', input_sha256=proof)
    try:
        for path in (Path(__file__), HERE/'WORK_VS_TIME_PLOT.md'):
            read(path, proof)
        for name, digest in GOOGLE_SOURCES.items():
            read(GOOGLE_PACKAGE/name, proof, digest)
        # These imports and the strict archive replay happen only at explicit runtime,
        # after the full campaign and both existing analyses have completed.
        spec = importlib.util.spec_from_file_location('prefix_work_time_existing_plot', GOOGLE_PACKAGE/'plot_google.py')
        helper = importlib.util.module_from_spec(spec); spec.loader.exec_module(helper)
        summary, tables, existing_proof, review = helper.load(args.google_capture.resolve(),
            args.google_analysis.resolve(), args.google_adjacent.resolve())
        merge(proof, existing_proof)
        work, fingerprints, work_source, work_info = load_work(args.work_manifest, proof)
        need(existing_proof.get(work_info['capture']) == work_info['input_sha256'][work_info['capture']]
             and existing_proof.get(work_info['build_record']) == work_info['build_record_sha256'],
             'Google and selected work audit do not bind the same full-work capture/native build')
        time_source = args.google_analysis.resolve().parent/'native-times.csv'
        rows = plotted_rows(tables['times'], work, fingerprints, time_source, work_source, proof)
        path = output/'plotted-rows.csv'
        with path.open('x', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
        render(rows, output)
        review.recheck(proof)
        status.update(validation='pass', plotted_rows=396, native_timing_points=264,
            work_points_repeated_by_clock=132, process_curves=12, clocks=list(CLOCKS), sizes=list(SIZES),
            anchor_n=16384, figure_count=1, work_capture=work_info['capture'],
            inherited_google_arithmetic_schema=summary['schema'], source_timing_rows=528,
            selected_prefix_timing_rows=264, unplotted_reference_timing_rows=264,
            rows_removed_within_selected_prefix_scope=0)
    except BaseException as error:
        status.update(validation='failed', error=repr(error)); raise
    finally:
        status['output_sha256'] = {p.name:sha(p) for p in output.iterdir() if p.is_file()}
        (output/'figure.json').write_text(json.dumps(status, indent=2, allow_nan=False)+'\n')
    print(json.dumps({'validation':'pass','plotted_rows':396,'visual_qa':'pending'}))


if __name__ == '__main__':
    main()
