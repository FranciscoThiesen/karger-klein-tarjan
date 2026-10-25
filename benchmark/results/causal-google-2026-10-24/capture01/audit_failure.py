"""Independent closed-record audit; stdlib only, no project imports or processes."""
from pathlib import Path
import datetime
import hashlib
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    def pairs(items):
        out = {}
        for k, v in items:
            require(k not in out, 'duplicate key')
            out[k] = v
        return out
    return json.loads(Path(path).read_text(), object_pairs_hook=pairs)


def utc(ns):
    return datetime.datetime.fromtimestamp(ns / 1e9, datetime.timezone.utc).isoformat()


def write(path, value):
    with path.open('x') as f:
        json.dump(value, f, indent=2)
        f.write('\n')


def main():
    names = ['continuous-campaign.json', 'power-events.txt']
    for i in range(2):
        names += [f'curve-{i:02d}.{s}' for s in ('json', 'stdout', 'stderr')]
        names += [f'{i:02d}.csv', f'{i:02d}.benchmark.json']
    paths = [HERE/n for n in names]
    paths += [ROOT/'benchmark/causal_google'/n for n in ('run.py','COMMANDS.json','PREPARATION.json')]
    paths += [ROOT/'benchmark/continuous_clock_guard/continuous_guard.py', Path(__file__).resolve()]
    bound = {str(p): sha(p) for p in paths}
    require(not (HERE/'capture.json').exists() and not (HERE/'capture.pending.json').exists(), 'unexpected accepted publication')
    summary = read(HERE/'continuous-campaign.json')
    require(summary['validation']=='failed' and summary['timing_quality']=='timing_quality_rejected'
            and summary['campaign_aborted'] is True and summary['completed_children']==1
            and summary['validated_curves']==1, 'failed campaign declaration')
    require(summary['campaign_budget_ns']==7200*10**9 and summary['suspend_tolerance_ns']==10**6
            and summary['max_bracket_ns']==100000, 'policy limits')
    samples = summary['samples']; require(len(samples)==400, 'sample count')
    records = [read(HERE/f'curve-{i:02d}.json') for i in range(2)]
    commands = read(ROOT/'benchmark/causal_google/COMMANDS.json')['commands']
    owners = {}
    for i, r in enumerate(records):
        require(r['command']==commands[i]['argv'] and r['cwd']==str(ROOT), 'command/cwd join')
        require(r['schema']=='kkt_continuous_owned_v1' and r['deadline_seconds']==300
                and r['rss_limit_bytes']==12*1024**3, 'receipt policy')
        for suffix in ('stdout','stderr'):
            require(sha(HERE/f'curve-{i:02d}.{suffix}')==r[suffix+'_sha256'], 'stream hash')
        for s in r['clock_samples']:
            require(s['index'] not in owners and samples[s['index']]==s, 'child sample join')
            owners[s['index']] = r
        require(r['campaign_origin']==samples[0], 'campaign origin join')
        cleanup = r['cleanup']; group = cleanup['group_verification']
        require(type(r['pgid']) is int and r['pgid']>1 and cleanup['process_group']==r['pgid']
                and group['process_group']==r['pgid'], 'owned group identity')
        require(r['group_empty'] is True and r['native_process_may_still_be_running'] is False
                and cleanup['native_exit_known'] is True and cleanup['group_exit_known'] is True
                and cleanup['native_process_may_still_be_running'] is False
                and group['validation']=='pass' and group['members']==[] and group['rss_kib']==0,
                'owned exit not proven by receipt')
        require(r['exit_code']==cleanup['returncode'], 'returncode mismatch')
    require(records[0]['validation']=='pass' and records[0]['exit_code']==0
            and records[0]['cleanup']['signals']==[], 'first curve status')
    require(records[1]['validation']=='failed' and records[1]['exit_code']==-15
            and records[1]['cleanup']['signals']==['SIGTERM']
            and 'exit_observed_continuous_ns' not in records[1], 'failed curve shutdown')
    reasons=[]; previous=None; first_bad=None
    def reject(reason):
        if reason not in reasons: reasons.append(reason)
    origin=samples[0]['raw']; origin_lower=origin['continuous_ns']-origin['uptime_after_ns']
    origin_upper=origin['continuous_ns']-origin['uptime_before_ns']
    for index,s in enumerate(samples):
        raw=s['raw']; require(s['index']==index and 'error' not in raw, 'raw sample shape')
        before,now,after=[raw[k] for k in ('uptime_before_ns','continuous_ns','uptime_after_ns')]
        require(all(type(x) is int and x>=0 for x in (before,now,after)), 'raw integer')
        width=after-before; require(0<=width<=100000, 'unhandled bracket rejection')
        require(previous is None or (now>=previous['continuous_ns'] and before>=previous['uptime_after_ns']), 'unhandled clock regression')
        lower,upper=now-after,now-before
        derived=dict(bracket_ns=width,offset_lower_ns=lower,offset_upper_ns=upper,
                     campaign_continuous_elapsed_ns=now-origin['continuous_ns'])
        if index:
            growth_lower,growth_upper=lower-origin_upper,upper-origin_lower
            derived.update(suspend_offset_growth_lower_ns=growth_lower,suspend_offset_growth_upper_ns=growth_upper)
            if growth_lower>10**6: reject('suspend_detected')
            elif origin_lower-upper>10**6: reject('clock_offset_regression')
            elif growth_upper>10**6: reject('suspend_classification_unknown')
        if derived['campaign_continuous_elapsed_ns']>=7200*10**9: reject('campaign_continuous_deadline')
        owner=owners.get(index)
        if owner and not s['label'].endswith(':before_launch'):
            elapsed=now-owner['started_continuous_ns'];require(elapsed>=0,'negative child duration')
            derived['child_continuous_elapsed_ns']=elapsed
            if elapsed>=300*10**9: reject('child_continuous_deadline')
        for key,value in derived.items(): require(s[key]==value,'derived clock mismatch: '+key)
        require(s['validation']==('failed' if reasons else 'pass'), 'sample acceptance mismatch')
        if reasons and first_bad is None:first_bad=index
        previous=raw
    require(reasons==summary['reasons']==records[1]['clock_reasons']==['suspend_detected','child_continuous_deadline'], 'reason mismatch')
    require(first_bad==397 and not records[0]['clock_reasons'], 'first failure location')
    a,b=samples[first_bad-1],samples[first_bad]
    jump=dict(previous_index=a['index'],first_failed_index=b['index'],previous_label=a['label'],failed_label=b['label'],
              previous_utc=utc(a['raw']['utc_ns']),failed_utc=utc(b['raw']['utc_ns']),
              continuous_delta_ns=b['raw']['continuous_ns']-a['raw']['continuous_ns'],
              uptime_delta_lower_ns=b['raw']['uptime_before_ns']-a['raw']['uptime_after_ns'],
              uptime_delta_upper_ns=b['raw']['uptime_after_ns']-a['raw']['uptime_before_ns'],
              offset_growth_lower_ns=b['suspend_offset_growth_lower_ns'],offset_growth_upper_ns=b['suspend_offset_growth_upper_ns'],
              child_elapsed_at_rejection_ns=b['child_continuous_elapsed_ns'],
              campaign_elapsed_at_rejection_ns=b['campaign_continuous_elapsed_ns'])
    power=(HERE/'power-events.txt').read_text().splitlines()
    require("2026-10-24 23:25:14 -0700 Sleep" in power[0] and "Clamshell Sleep" in power[0]
            and 'Using Batt' in power[0] and '1429 secs' in power[0]
            and '2026-10-24 23:49:03 -0700 DarkWake' in power[1], 'expected root-provided power evidence')
    result=dict(schema='kkt_causal_google_failure_audit_v1',audit_validation='pass',campaign_validation='failed',
                timing_quality='timing_quality_rejected',accepted_complete_campaign=False,
                samples_independently_recomputed=400,recorded_successful_curves=1,failed_curve_index=1,
                jump=jump,cleanup=[dict(index=i,pgid=r['pgid'],exit_code=r['exit_code'],cleanup=r['cleanup']) for i,r in enumerate(records)],
                final_campaign_continuous_elapsed_ns=samples[-1]['campaign_continuous_elapsed_ns'],
                power_evidence_scope='Root-provided filtered readback; no power query or live process probe executed by auditor.',
                relevant_power_lines=power[:2],partial_files_retained=True,partial_timings_analyzed=False,
                input_sha256=bound,native_execution=False,project_imports=False)
    for p,h in bound.items():require(sha(p)==h,'input drift')
    write(HERE/'FAILURE_AUDIT.json',result)
    note='''The campaign is timing-quality rejected and incomplete. It recorded one validated curve, then failed during curve-01; no capture.json or capture.pending.json was published. Partial CSV, library and stream files remain failed-attempt evidence, not an accepted complete matrix or a replacement performance result.

Independent stdlib reconstruction matched all 400 clock samples and both child-to-campaign sample sequences. The first rejection is sample 397, curve-01:after_wait. Continuous time advanced 1430.533586085 seconds from the preceding sample while uptime advanced only 2.052141792–2.052147084 seconds. Offset growth from campaign start is bounded by 1428.481417085–1428.481444543 seconds, far above the 1 ms tolerance. The 4,750 ns read bracket meets the 100,000 ns limit. The child had accumulated 1606.845957251 continuous seconds, exceeding its 300-second deadline. The campaign total at rejection was 1690.481631085 seconds, below its 7200-second limit. Both recorded reasons, suspend_detected and child_continuous_deadline, are supported; the campaign deadline was not reached.

Root's filtered power-events.txt records Clamshell Sleep on battery at 2026-10-24 23:25:14 -0700 and DarkWake at 23:49:03, showing 1429 seconds. These correspond to 06:25:14 and 06:49:03 UTC and align with the guard gap from 06:25:13.340141 to 06:49:03.870660 UTC. This is explicit clamshell-sleep evidence, not an inferred thermal cause. The integer-second power log and high-resolution offset interval have different precision and boundaries. Later maintenance sleeps in the retained log occurred after this attempt stopped.

Cleanup evidence is complete for both owned groups. Curve-00 PGID 63149 exited 0 and was verified empty. Failed curve-01 PGID 63283 received SIGTERM, returned −15, and was verified empty with native_exit_known=true, group_exit_known=true and native_process_may_still_be_running=false. No SIGKILL or unknown-cleanup condition is recorded. This conclusion concerns the closed owned-process receipts; no new live system scan was performed. No later child was launched by this campaign.

Every receipt/stdout/stderr hash and the bound guard/wrapper source hashes were checked. Original records were not edited. This audit used only stdlib file arithmetic: no project imports, native work, profiling, power query, active-output reads, or partial-timing analysis. FAILURE_AUDIT.json retains exact nanosecond calculations, cleanup details and all input hashes.
'''
    (HERE/'FAILURE_AUDIT.md').write_text(note)
    write(HERE/'FAILURE_AUDIT_REVIEW.json',dict(validation='pass',audit_sha256=sha(HERE/'FAILURE_AUDIT.json'),
           note_sha256=sha(HERE/'FAILURE_AUDIT.md'),source_sha256=sha(Path(__file__))))
    print(json.dumps(dict(audit_sha256=sha(HERE/'FAILURE_AUDIT.json'),note_sha256=sha(HERE/'FAILURE_AUDIT.md'),
                         review_sha256=sha(HERE/'FAILURE_AUDIT_REVIEW.json')),indent=2))


if __name__=='__main__': main()
