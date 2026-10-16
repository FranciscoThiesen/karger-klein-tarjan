"""Pure validation of prepared branch diagnostic stdout; no runner imports."""
from fractions import Fraction
import json
import re

MAX_U64 = (1 << 64)-1
MAX_INT = (1 << 31)-1
WORK_FIELDS = tuple(('kkt_calls kkt_vertices kkt_edges current_depth max_depth '
    'root_after_two_vertices root_after_two_edges contraction_calls contraction_vertices contraction_edges '
    'contraction_vertex_visits contraction_edge_visits contraction_arc_visits contraction_output_vertices '
    'contraction_output_edges isolation_calls isolation_vertex_visits isolation_edge_visits sampling_calls '
    'sampling_edge_visits sampled_edges kkt_edge_visits filtered_edges verifier_calls verifier_vertices '
    'verifier_edges verifier_forest_edges verifier_components verifier_tree_calls verifier_tree_vertices '
    'verifier_tree_edges verifier_vertex_visits verifier_edge_visits verifier_arc_visits verifier_queries '
    'fbt_calls fbt_input_vertices fbt_rounds fbt_round_vertices fbt_round_edges fbt_vertex_visits '
    'fbt_edge_visits fbt_arc_visits fbt_output_vertices path_init_vertices path_visit_vertices '
    'path_query_visits path_binary_search_calls path_binary_search_steps path_max_height median_entries '
    'lca_calls lca_queries lca_vertices lca_euler_entries lca_log_entries lca_block_scan_visits '
    'lca_sparse_cells lca_mask_slots lca_micro_tables lca_micro_cells initialized_slots '
    'edge_materializations hash_lookup_calls hash_insert_items').split())
PHASES = tuple(('api input recursion contraction minimum_scan sampling isolation forest_recovery '
    'partition tree_setup fbt lca_build queries query_gather mark_scatter path_solve median_table '
    'path_walk filtering output').split())
PHASE_FIELDS = set('wall_ns calls allocations requested_bytes usable_bytes deallocations freed_usable_bytes'.split())
RAW_FIELDS = set(('schema family n m graph_seed sampling_seed input_fingerprint topology_fingerprint '
    'repetition warmup wall_ns cpu_ns utc_start_ns utc_end_ns phase_total_ns peak_live_usable_bytes '
    'returned_live_usable_bytes phases work work_proxy validation').split())
SIDECAR_FIELDS = set(('schema validation aggregation solver_calls warmups repetitions includes_warmup '
    'timing_usable family n graph_seed sampling_seed buckets').split())
SCALARS = ('builds','vertices','euler_entries','sparse_cells')
ARRAYS = ('queries','query_weighted_vertices','query_weighted_euler_entries',
          'query_weighted_sparse_cells','middle_levels')
BUCKET_FIELDS = set(('vertex_log2',)+SCALARS+ARRAYS)
CASE_FIELDS = set('family n graph_seed sampling_seed'.split())
IDENTITY = ('family','n','m','graph_seed','sampling_seed','input_fingerprint','topology_fingerprint')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def uint(value):
    return type(value) is int and 0 <= value <= MAX_U64


def exact_fields(value, names, label):
    require(type(value) is dict and set(value) == set(names), label+' schema')


def object_pairs(pairs):
    result = {}
    for key,value in pairs:
        require(key not in result, 'duplicate JSON key')
        result[key] = value
    return result


def forbidden_constant(value):
    raise ValueError('nonfinite JSON constant: '+value)


def strict_json(text):
    return json.loads(text, object_pairs_hook=object_pairs, parse_constant=forbidden_constant)


def validate_case(case):
    exact_fields(case, CASE_FIELDS, 'case')
    require(case['family'] in ('leaf_hierarchy4','leaf_shuffled4','gnm_random'), 'case family')
    require(all(uint(case[k]) for k in CASE_FIELDS-{'family'}), 'case integer')
    require(case['n'] in (1024,16384,262144,1048576) and
            case['graph_seed'] in (19000013,19000043) and case['sampling_seed'] == 3001,
            'undeclared case')


def validate_raw(row, case, repetition):
    exact_fields(row, RAW_FIELDS, 'raw')
    require(row['schema'] == 'kkt_scaling_diagnostic_v1' and row['validation'] == 'pass', 'raw validation')
    require(all(row[k] == value for k,value in case.items()), 'raw case mismatch')
    integer_fields = RAW_FIELDS-{'schema','family','validation','warmup','phases','work'}
    require(all(uint(row[k]) for k in integer_fields), 'raw integer')
    require(row['m'] == row['n']*(16 if row['family'] == 'gnm_random' else 32), 'raw dimensions')
    require(row['repetition'] == repetition and type(row['warmup']) is bool and
            row['warmup'] == (repetition == 0), 'raw call identity')
    require(row['wall_ns'] > 0 and row['cpu_ns'] > 0 and
            row['utc_end_ns'] >= row['utc_start_ns'] > 0, 'raw clock domain')
    require(all(row[k] == 0 for k in ('phase_total_ns','peak_live_usable_bytes','returned_live_usable_bytes')),
            'diagnostic is not the work profile')
    exact_fields(row['work'],WORK_FIELDS,'work')
    require(len(WORK_FIELDS) == len(set(WORK_FIELDS)) == 65 and
            all(uint(value) for value in row['work'].values()), 'work counter domain')
    exact_fields(row['phases'],PHASES,'phases')
    for phase in row['phases'].values():
        exact_fields(phase,PHASE_FIELDS,'phase')
        require(all(uint(value) and value == 0 for value in phase.values()), 'nonzero work-build phase')


def ratio(numerator, denominator):
    return str(Fraction(numerator,denominator)) if denominator else None


def parse(stdout_text, case, expected_work_rows, observer):
    """Validate exactly two original raw rows plus one aggregate sidecar.

    expected_work_rows are the two already receipt/source-validated original
    packed-work JSON records for this exact input, in repetition order 0,1.
    This function does not validate native ownership, receipts or stderr.
    """
    validate_case(case)
    require(type(observer) is bool, 'observer must be boolean')
    require(type(stdout_text) is str and len(stdout_text) <= 1024*1024 and stdout_text.endswith('\n'),
            'stdout size/termination')
    lines = stdout_text.splitlines()
    require(len(lines) == 3 and all(lines), 'expected exactly three JSON lines')
    values = [strict_json(line) for line in lines]
    raw,sidecar = values[:2],values[2]
    require(type(expected_work_rows) in (list,tuple) and len(expected_work_rows) == 2, 'expected work pair')
    for repetition,(row,expected) in enumerate(zip(raw,expected_work_rows)):
        validate_raw(row,case,repetition); validate_raw(expected,case,repetition)
        require(all(row[k] == expected[k] for k in IDENTITY), 'archive identity/fingerprint mismatch')
        require(row['work'] == expected['work'] and row['work_proxy'] == expected['work_proxy'],
                'archive 65-field work mismatch')
    require(raw[0]['work'] == raw[1]['work'] and all(raw[0][k] == raw[1][k] for k in IDENTITY),
            'two solver calls differ')
    exact_fields(sidecar,SIDECAR_FIELDS,'sidecar')
    require(sidecar['schema'] == 'kkt_lca_branch_sidecar_v1' and sidecar['validation'] == 'observed' and
            sidecar['aggregation'] == 'whole_invocation', 'sidecar status/scope')
    require(all(sidecar[k] == value for k,value in case.items()) and
            all(uint(sidecar[k]) for k in ('n','graph_seed','sampling_seed','solver_calls','warmups','repetitions')),
            'sidecar case/integer')
    require(sidecar['solver_calls'] == 2 and sidecar['warmups'] == sidecar['repetitions'] == 1 and
            sidecar['includes_warmup'] is True and sidecar['timing_usable'] is False, 'sidecar call accounting')
    require(type(sidecar['buckets']) is list and len(sidecar['buckets']) == 32, 'bucket matrix')
    totals = {key:0 for key in SCALARS}
    totals.update({key:[0]*(32 if key == 'middle_levels' else 3) for key in ARRAYS})
    summaries = []
    for index,b in enumerate(sidecar['buckets']):
        exact_fields(b,BUCKET_FIELDS,'bucket')
        require(uint(b['vertex_log2']) and b['vertex_log2'] == index, 'bucket order/domain')
        require(all(uint(b[k]) for k in SCALARS), 'bucket scalar domain')
        for name in ARRAYS:
            require(type(b[name]) is list and len(b[name]) == (32 if name == 'middle_levels' else 3) and
                    all(uint(v) for v in b[name]), 'bucket array domain')
        counts = [b[k] for k in SCALARS]+[v for k in ARRAYS for v in b[k]]
        require(len(counts) == 48, 'bucket field count')
        if not observer:
            require(not any(counts), 'macro-off observer recorded work')
        require(sum(b['middle_levels']) == b['queries'][2] and b['middle_levels'][31] == 0,
                'middle-level reconciliation/domain')
        if index == 31:
            require(not any(counts), 'bucket outside positive int domain')
        else:
            lower,upper = 1 << index,min((1 << (index+1))-1,MAX_INT)
            require(lower*b['builds'] <= b['vertices'] <= upper*b['builds'], 'construction bucket range')
            require(b['euler_entries'] == 2*b['vertices']-b['builds'], 'construction Euler identity')
            require(b['builds'] <= b['sparse_cells'] <= 31*b['euler_entries'], 'construction sparse range')
            if not b['builds']:
                require(not any(counts), 'queries without a construction')
            for kind,q in enumerate(b['queries']):
                v,e,s = (b[name][kind] for name in ARRAYS[1:4])
                require(lower*q <= v <= upper*q and e == 2*v-q and q <= s <= 31*e,
                        'query-weighted range/Euler identity')
        for name in SCALARS: totals[name] += b[name]
        for name in ARRAYS:
            totals[name] = [a+c for a,c in zip(totals[name],b[name])]
        summaries.append(dict(vertex_log2=index,queries=list(b['queries']),
            query_weighted_mean_vertices=[ratio(v,q) for v,q in zip(b['query_weighted_vertices'],b['queries'])],
            query_weighted_mean_euler_entries=[ratio(v,q) for v,q in zip(b['query_weighted_euler_entries'],b['queries'])],
            query_weighted_mean_sparse_cells=[ratio(v,q) for v,q in zip(b['query_weighted_sparse_cells'],b['queries'])]))
    total_queries = sum(totals['queries'])
    if observer:
        for count,field in (('builds','lca_calls'),('vertices','lca_vertices'),
                            ('euler_entries','lca_euler_entries'),('sparse_cells','lca_sparse_cells')):
            require(totals[count] == sum(row['work'][field] for row in raw), 'two-call '+field+' reconciliation')
        require(total_queries == sum(row['work']['lca_queries'] for row in raw), 'two-call query reconciliation')
    return raw,sidecar,dict(observer=observer,solver_calls=2,timing_usable=False,totals=totals,
        total_queries=total_queries,branch_fractions=[ratio(q,total_queries) for q in totals['queries']],
        by_vertex_log2=summaries)


def check_focused(stdout, stderr):
    pattern = (r'PASS lca_branch_focused trees=300 empty_query_cases=2 pairs_per_policy=740040 '
               r'policies=3 negatives=42 levels_mask=511 same=(\d+) adjacent=(\d+) '
               r'middle=(\d+) partial_tail=(\d+)\n')
    require(type(stdout) is str and len(stdout) < 1024 and stderr == '', 'focused output domain')
    match = re.fullmatch(pattern,stdout)
    require(match is not None, 'focused completion marker')
    same,adjacent,middle,tail = map(int,match.groups())
    require(min(same,adjacent,middle,tail) > 0 and same+adjacent+middle == 740040 and tail <= 740040,
            'focused coverage arithmetic')
    return dict(trees=300,empty_query_cases=2,pairs_per_policy=740040,policies=3,negative_cases=42,
                levels_mask=511,same=same,adjacent=adjacent,middle=middle,partial_tail=tail)
