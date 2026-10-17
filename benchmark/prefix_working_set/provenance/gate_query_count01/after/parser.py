"""Strict, stdlib-only working-set record/schedule validation; no native launches."""
import json

SEEDS = (19000013, 19000043)
SPEC_KEYS = set('height qbits low high seed order rotation reps'.split())
FIELDS = set('schema height n q seed order rotation position target_bits condition_position condition width_bits repetition warmup checksum wall_ns cpu_ns utc_start_ns utc_end_ns stream_digest unique_endpoints touched_label_bytes addressable_label_bytes cacheline_bytes page_bytes touched_cachelines touched_pages label_base_address pair_buffer_address full_label_bytes pair_buffer_bytes coverage_buffer_bytes coverage_buffer_address maximum_label_bits constructor_ns setup_ns validation'.split())
TEXT = {'schema','order','condition','validation'}
PROCESS = 'height n q seed order rotation cacheline_bytes page_bytes label_base_address pair_buffer_address full_label_bytes pair_buffer_bytes coverage_buffer_bytes coverage_buffer_address maximum_label_bits constructor_ns setup_ns'.split()
STREAM = 'stream_digest unique_endpoints touched_label_bytes addressable_label_bytes touched_cachelines touched_pages'.split()


def require(yes, why):
    if not yes: raise ValueError(why)


def strict_json(text):
    def pairs(items):
        value = {}
        for key, item in items:
            require(key not in value, 'duplicate JSON key'); value[key] = item
        return value
    return json.loads(text, object_pairs_hook=pairs,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError('nonfinite JSON')))


def uint(value): return type(value) is int and 0 <= value < 2**64
def power_two(value): return uint(value) and value > 0 and value & (value-1) == 0


def check_spec(spec):
    require(type(spec) is dict and set(spec)==SPEC_KEYS, 'spec schema')
    require(all(uint(spec[k]) for k in SPEC_KEYS-{'order'}), 'spec integer types')
    h, q, lo, hi, seed, rotation, reps = [spec[k] for k in ('height','qbits','low','high','seed','rotation','reps')]
    require(2<=h<=22 and 8<=q<=20 and 0<=lo<=hi<=h-2 and 0<seed<2**32
            and rotation<=3 and 1<=reps<=3 and spec['order'] in ('ascending','descending'), 'spec bounds')


def campaign():
    return [dict(height=22,qbits=20,low=6,high=20,seed=seed,order=order,rotation=i,reps=3)
            for i,(seed,order) in enumerate(((SEEDS[0],'ascending'),(SEEDS[0],'descending'),
                                            (SEEDS[1],'descending'),(SEEDS[1],'ascending')))]


def smoke():
    return [dict(height=2,qbits=16,low=0,high=0,seed=SEEDS[0],order='ascending',rotation=0,reps=1),
            dict(height=10,qbits=12,low=6,high=8,seed=SEEDS[1],order='descending',rotation=1,reps=1)]


def arguments(spec):
    check_spec(spec)
    return [str(spec[k]) for k in ('height','qbits','low','high','seed','order','rotation','reps')]


def schedule(spec):
    check_spec(spec); result=[]
    widths=list(range(spec['low'],spec['high']+1))
    if spec['order']=='descending': widths.reverse()
    for position,target in enumerate(widths):
        for cpos in range(2):
            condition='target' if cpos==(position+spec['rotation'])%2 else 'anchor'
            for rep in range(spec['reps']+1):
                result.append(dict(position=position,target_bits=target,condition_position=cpos,
                                   condition=condition,width_bits=target if condition=='target' else spec['low'],
                                   repetition=rep,warmup=rep==0))
    return result


def parse(stdout, stderr, spec):
    require(stderr=='', 'diagnostic stderr')
    expected=schedule(spec); lines=stdout.splitlines()
    require(len(lines)==len(expected), 'incomplete or extra diagnostic rows')
    rows=[strict_json(line) for line in lines]
    by_width={}; process=None; last_end=0
    for row,wanted in zip(rows,expected):
        require(type(row) is dict and set(row)==FIELDS, 'row schema')
        require(all(uint(row[k]) for k in FIELDS-TEXT-{'warmup'}) and type(row['warmup']) is bool, 'row scalar types')
        require(row['schema']=='kkt_prefix_working_set_row_v1' and row['validation']=='pass', 'row status')
        require(all(type(row[k]) is type(v) and row[k]==v for k,v in wanted.items()), 'schedule drift')
        require(all(row[k]==spec[k] for k in ('height','seed','order','rotation')), 'process identity')
        n=2*(1<<spec['height'])-1; q=1<<spec['qbits']; width=1<<row['width_bits']
        require(row['n']==n and row['q']==row['checksum']==q and row['maximum_label_bits']==2*spec['height']-1,
                'geometry/checksum drift')
        require(row['full_label_bytes']==16*n and row['pair_buffer_bytes']==8*q
                and row['coverage_buffer_bytes']==2*(1<<spec['high'])
                and row['addressable_label_bytes']==32*width, 'payload dimensions')
        unique=row['unique_endpoints']
        require(2<=unique<=2*min(q,width) and row['touched_label_bytes']==16*unique, 'unique footprint')
        require(power_two(row['cacheline_bytes']) and row['cacheline_bytes']>=8 and power_two(row['page_bytes']), 'granules')
        for count,granule in (('touched_cachelines','cacheline_bytes'),('touched_pages','page_bytes')):
            require(0<row[count]<=2*unique and row[count]*row[granule]>=16*unique, 'coverage granule bound')
        require(row['label_base_address']>0 and row['label_base_address']%8==0
                and row['pair_buffer_address']>0 and row['pair_buffer_address']%4==0
                and row['coverage_buffer_address']>0, 'addresses')
        require(0<row['constructor_ns']<=row['setup_ns'] and row['wall_ns']>0 and row['cpu_ns']>0
                and last_end<=row['utc_start_ns']<row['utc_end_ns'], 'clocks')
        last_end=row['utc_end_ns']
        current=tuple(row[k] for k in PROCESS)
        if process is None: process=current
        require(current==process, 'process allocations/metadata changed')
        signature=tuple(row[k] for k in STREAM)
        previous=by_width.setdefault(row['width_bits'],signature)
        require(previous==signature, 'same masked stream or coverage changed within process')
    return rows


def check_campaign(curves):
    require(len(curves)==4, 'four fresh process curves required')
    signatures={}; count=0
    for spec,rows in zip(campaign(),curves):
        # Reuse every strict row check even for caller-supplied Python objects.
        checked=parse('\n'.join(json.dumps(r) for r in rows),'',spec); count+=len(checked)
        for row in checked:
            key=(row['seed'],row['width_bits'])
            value=(row['stream_digest'],row['unique_endpoints'],row['touched_label_bytes'])
            require(signatures.setdefault(key,value)==value, 'same seed/width differs across size orders')
    require(count==480 and sum(not r['warmup'] for rows in curves for r in rows)==360, 'campaign row count')
    return dict(processes=4,rows=480,warmups=120,timed_calls=360,widths=15,seeds=2,
                interpretation='requested-address locality diagnostic; not full solver timing or complexity')
