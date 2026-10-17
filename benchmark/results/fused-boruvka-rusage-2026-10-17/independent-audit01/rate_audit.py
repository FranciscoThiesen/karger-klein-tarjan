"""Supplement the completed raw audit with exact clock/rate/P-share diagnostics."""
from pathlib import Path
from fractions import Fraction as F
import csv, hashlib, json
R=Path(__file__).resolve().parent
BOUND={}
def read(p):
 p=Path(p).resolve();b=p.read_bytes();BOUND[str(p)]=hashlib.sha256(b).hexdigest();return b
def rows(name):return list(csv.DictReader(read(R/'recomputed'/name).decode().splitlines()))
def fr(a,b):return str(F(a,b)) if b else None
def add(r,name,x):r[name+'_exact']=None if x is None else str(x);r[name+'_decimal']=None if x is None else float(x)
def write_csv(name,table):
 with (R/name).open('x',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(table[0]));w.writeheader();w.writerows(table)
def main():
 read(__file__);audit=json.loads(read(R/'AUDIT.json'));assert audit['validation']=='pass' and audit['cells_checked']==27000
 calls=rows('calls.csv');cases=rows('cases.csv');pairs=rows('pairs.csv');endpoints=rows('endpoints.csv')
 assert len(calls)==144 and len(cases)==48 and len(pairs)==24 and len(endpoints)==24
 timeline=[];call_table=[];pair_rates=[]
 for x in sorted(cases,key=lambda x:int(x['launch_index'])):
  t={k:x[k] for k in ('launch_index','case_index','policy','family','graph_seed','n','m','N','order','position','input_fingerprint','topology_fingerprint')}
  for k in ('instructions','cycles','wall_ns','cpu_ns'):
   t['sum_'+k]=int(x['sum_'+k]);t[k+'_repeat_1']=int(x[k+'_repeat_1']);t[k+'_repeat_2']=int(x[k+'_repeat_2']);add(t,k+'_repeat_max_over_min',F(x[k+'_repeat_max_over_min_exact']))
  add(t,'counted_cycles_per_cpu_ns',F(t['sum_cycles'],t['sum_cpu_ns']))
  add(t,'counted_cycles_per_wall_ns',F(t['sum_cycles'],t['sum_wall_ns']))
  for k in ('p_instruction_share','p_cycle_share','p_time_share','kernel_tick_share','cpu_over_wall'):add(t,k,F(x['coherent_'+k+'_exact']))
  timeline.append(t)
 for x in calls:
  t={k:x[k] for k in ('launch_index','case_index','policy','family','graph_seed','n','order','position','repetition','warmup','pid','input_fingerprint','topology_fingerprint')}
  for k in ('instructions','cycles','pinstructions','pcycles','wall_ns','cpu_ns','user_time_mach','system_time_mach','user_ptime_mach','system_ptime_mach','before_read_wall_ns','after_read_wall_ns','counter_envelope_min_wall_ns','counter_envelope_max_wall_ns'):t[k]=int(x[k])
  ticks=t['user_time_mach']+t['system_time_mach'];pticks=t['user_ptime_mach']+t['system_ptime_mach']
  add(t,'counted_cycles_per_cpu_ns',F(t['cycles'],t['cpu_ns']));add(t,'counted_cycles_per_wall_ns',F(t['cycles'],t['wall_ns']))
  add(t,'p_instruction_share',F(t['pinstructions'],t['instructions']));add(t,'p_cycle_share',F(t['pcycles'],t['cycles']));add(t,'p_time_share',F(pticks,ticks))
  add(t,'kernel_tick_share',F(t['system_time_mach'],ticks));add(t,'cpu_over_wall',F(t['cpu_ns'],t['wall_ns']))
  mach_ns=F(ticks*int(x['timebase_numer']),int(x['timebase_denom']));add(t,'rusage_cpu_ns_over_inner_cpu_ns',mach_ns/t['cpu_ns'])
  add(t,'counter_envelope_max_over_inner_wall',F(t['counter_envelope_max_wall_ns'],t['wall_ns']))
  call_table.append(t)
 lookup={(x['policy'],x['family'],x['graph_seed'],x['n']):x for x in timeline}
 for x in pairs:
  a=lookup['reference',x['family'],x['graph_seed'],x['n']];b=lookup['fused',x['family'],x['graph_seed'],x['n']]
  t={k:x[k] for k in ('case_index','family','graph_seed','n','m','N','order','input_fingerprint','topology_fingerprint')}
  for p,z in [('reference',a),('fused',b)]:
   for k in ('counted_cycles_per_cpu_ns','counted_cycles_per_wall_ns','p_instruction_share','p_cycle_share','p_time_share','kernel_tick_share','cpu_over_wall'):add(t,p+'_'+k,F(z[k+'_exact']))
  for k in ('instructions_per_N','cycles_per_instruction','cycles_per_N','wall_ns_per_N','cpu_ns_per_N'):add(t,'fused_over_reference_'+k,F(x['fused_over_reference_coherent_'+k+'_exact']))
  rate=F(b['counted_cycles_per_cpu_ns_exact'])/F(a['counted_cycles_per_cpu_ns_exact']);add(t,'fused_over_reference_counted_rate',rate)
  assert F(t['fused_over_reference_cycles_per_N_exact'])/rate==F(t['fused_over_reference_cpu_ns_per_N_exact'])
  t['exact_rate_identity']='C_B/C_A divided by (C_B/CPU_B)/(C_A/CPU_A) equals CPU_B/CPU_A'
  t['cycles_lower_clock_higher']=F(t['fused_over_reference_cycles_per_N_exact'])<1 and (F(t['fused_over_reference_wall_ns_per_N_exact'])>1 or F(t['fused_over_reference_cpu_ns_per_N_exact'])>1)
  pair_rates.append(t)
 write_csv('case_rate_timeline.csv',timeline);write_csv('call_rate_diagnostics.csv',call_table);write_csv('paired_rate_diagnostics.csv',pair_rates)
 anomaly=[x for x in call_table if x['family']=='leaf_hierarchy4' and x['graph_seed']=='19000043' and x['n']=='1048576'];assert len(anomaly)==6
 bycase={(x['policy'],x['repetition']):x for x in anomaly}
 repeats=[]
 for rep in ('0','1','2'):
  a=bycase['reference',rep];b=bycase['fused',rep];t={'repetition':int(rep),'warmup':rep=='0'}
  for k in ('instructions','cycles','wall_ns','cpu_ns'):add(t,'fused_over_reference_'+k,F(b[k],a[k]))
  repeats.append(t)
 growth={}
 for lo in ('1024','16384'):
  growth[lo]={}
  for policy in ('reference','fused'):
   growth[lo][policy]={}
   selected=[x for x in endpoints if x['n_lo']==lo and x['policy']==policy];assert len(selected)==6
   for k in ('instructions_per_N','cycles_per_instruction','cycles_per_N','wall_ns_per_N','cpu_ns_per_N'):
    v=[F(x['coherent_'+k+'_growth_exact']) for x in selected];growth[lo][policy][k]={'min_exact':str(min(v)),'max_exact':str(max(v)),'min':float(min(v)),'max':float(max(v))}
 outputs={name:hashlib.sha256((R/name).read_bytes()).hexdigest() for name in ('case_rate_timeline.csv','call_rate_diagnostics.csv','paired_rate_diagnostics.csv')}
 result={'schema':'kkt_fused_boruvka_rate_disagreement_supplement_v1','validation':'pass','input_sha256':BOUND,'output_sha256':outputs,'row_counts':{'case_rate_timeline':48,'call_rate_diagnostics':144,'paired_rate_diagnostics':24},'cycle_lower_clock_higher_cases':[x for x in pair_rates if x['cycles_lower_clock_higher']],'anomaly_six_calls':anomaly,'anomaly_repeat_ratios':repeats,'anomaly_all_reported_p_deltas_equal_totals':all(x['instructions']==x['pinstructions'] and x['cycles']==x['pcycles'] and x['user_time_mach']==x['user_ptime_mach'] and x['system_time_mach']==x['system_ptime_mach'] for x in anomaly),'endpoint_ranges':growth,'interpretation_limit':'Ratios of separately bounded counted cycles and CPU/steady clocks; not a direct clock-frequency measurement or a cause diagnosis. Same reported P shares do not identify a physical core, frequency, PMU calibration or scheduler state.'}
 for p,h in BOUND.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h,p
 (R/'RATE_AUDIT.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps({'validation':'pass','clock_disagreements':len(result['cycle_lower_clock_higher_cases']),'anomaly_all_P_equal':result['anomaly_all_reported_p_deltas_equal_totals'],'repeat_ratios':repeats,'output_sha256':outputs},indent=2))
if __name__=='__main__':main()
