"""Pure source-independent flag and 65-counter contracts for prefix-label depth queries."""
WORK_FIELDS=tuple(('kkt_calls kkt_vertices kkt_edges current_depth max_depth '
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
CHANGED_FIELDS=('initialized_slots','lca_block_scan_visits')
PREFIX='-DKKT_EXPERIMENT_PREFIX_LABEL_DEPTH'
PACKED='-DKKT_EXPERIMENT_PACKED_MINIMUM'
COMPOSED='-DKKT_EXPERIMENT_COMPOSE_QUOTIENT_MAP'
DEPTH='-DKKT_EXPERIMENT_DEPTH_QUERIES'


def require(ok,message):
    if not ok:raise RuntimeError(message)


def defines(parent_policy,policy,kind,source,variants):
    require(parent_policy=='composed','unresolved accepted parent policy')
    require(policy in ('reference','prefix','old_parent') and kind in ('reference','work','phase'),'unknown policy/profile')
    flags=list(variants[kind])+[DEPTH]
    if source=='kkt/kkt.cpp':
        flags.append(PACKED)
        if parent_policy=='composed':flags.append(COMPOSED)
    if source=='verifier/verifier_v2.cpp' and policy=='prefix':flags.append(PREFIX)
    return flags


def validate(row):
    require(len(WORK_FIELDS)==len(set(WORK_FIELDS))==65,'internal counter schema')
    require(type(row) is dict and set(row)==set(WORK_FIELDS),'work counter schema mismatch')
    require(all(type(v) is int and 0<=v<2**64 for v in row.values()),'work counter domain')


def expected_delta(field,reference):
    return (3 if field=='initialized_slots' else 2 if field=='lca_block_scan_visits' else 0)*reference['lca_vertices']


def compare(reference,candidate):
    """Two initialized label words plus scratch and two added vertex traversals."""
    validate(reference);validate(candidate)
    vertices=reference['lca_vertices']
    for field in WORK_FIELDS:
        expected=expected_delta(field,reference)
        require(candidate[field]-reference[field]==expected,'unexpected prefix work delta: '+field)
    return vertices


def equal_work(rows):
    require(set(rows)=={'old_parent','reference','prefix'},'all three work policies required')
    validate(rows['old_parent'])
    require(rows['old_parent']==rows['reference'],'unchanged parent/reference work differs')
    return compare(rows['reference'],rows['prefix'])


def phase_counts(rows):
    """Retain both sequential lca_build scopes; this is not a second lca_calls charge."""
    require(set(rows)=={'reference','prefix'} and len(rows['reference'])==len(rows['prefix'])>0,
            'phase policy/repetition matrix')
    for reference,candidate in zip(rows['reference'],rows['prefix']):
        left,right=reference['phases'],candidate['phases']
        require(set(left)==set(right) and 'lca_build' in left,'phase schema differs')
        for name in left:
            a,b=left[name]['calls'],right[name]['calls']
            require(type(a) is int and type(b) is int and 0<=a<2**64 and 0<=b<2**64,
                    'phase call count domain')
            require(b==(2*a if name=='lca_build' else a),'phase call count differs: '+name)
