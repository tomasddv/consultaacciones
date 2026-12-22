"""Build the publishable artifact exclusively from complete, verified extracts."""
import csv,json,re,argparse
from pathlib import Path
from datetime import datetime
from decimal import Decimal
from verified_discounts import fold

def read(path): return json.loads(path.read_text(encoding='utf-8'))
def day(v): return datetime.strptime(v,'%d/%m/%Y').date().isoformat()
def amount(v):
    d=Decimal(str(v).replace(',','.'))
    if not d.is_finite() or d<0: raise ValueError(f'Invalid amount {v}')
    return str(d)
def parse(row):
    aid,name,start,end,group,products,raw_tiers,renewal,cap,*rest=row
    m=re.match(r'^(\d+)\s*[-–]\s*(.*)',group)
    if not m: raise ValueError(f'Unrecognized group: {aid}: {group}')
    tiers=[]
    for lo,hi,pct in raw_tiers:
        tier={'min':amount(lo),'max':None if fold(hi)=='SIN LIMITE' else amount(hi),'pct':amount(pct)}
        if tier['max'] is not None and Decimal(tier['min'])>Decimal(tier['max']): raise ValueError(aid)
        tiers.append(tier)
    tiers.sort(key=lambda x:Decimal(x['min']))
    local=rest[0] if rest else ''
    status='verified' if not local else 'conditional'
    # 3665: exact group name and unique local ID 3203 were verified in the local master;
    # company ID 20000797 maps to this local group, with six active members.
    # Never assume this equivalence for other local predicates.
    if str(aid)=='3665' and m.group(1)=='3203' and fold(local)=='GRUPO CLIENTES: EXCEPCION TOPE CORE LLENADO AS':
        status='verified'
    return dict(id=str(aid),name=name,start=day(start),end=day(end),group_id=m.group(1),group=group,products=products,tiers=tiers,renewal=renewal,cap=cap,local_group=local,status=status)

def build(source, expected_date, allowed_pending_groups=()):
    source=Path(source)
    inputs=[source/'first_verified.json',*sorted(source.glob('batch_*_uniform.json'))]
    actions=[parse(r) for p in inputs for r in read(p)]
    # Explicitly supplied normalized complex records; no assumptions on their benefit.
    complex_path=source/'complex_normalized.json'
    if complex_path.exists(): actions.extend(read(complex_path))
    expected=set(map(str,read(source/'ids.json')))
    seen={a['id'] for a in actions}
    if seen!=expected or len(seen)!=len(actions):
        raise ValueError(f'Incomplete action audit: {len(seen)}/{len(expected)}; missing {sorted(expected-seen)}, extras {sorted(seen-expected)}, duplicates {len(actions)-len(seen)}')
    scheduled_path=source/'scheduled.json'
    scheduled=[parse(r) for r in read(scheduled_path)] if scheduled_path.exists() else []
    if len({a['id'] for a in scheduled})!=len(scheduled) or any(a['id'] in seen or a['start']<=expected_date for a in scheduled):
        raise ValueError('Acción programada duplicada o no futura')
    raw=read(source/'groups_current.json')
    clients={}
    name_sources={}
    with (source/'customers_lookup.csv').open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):
            clients[r['codigo']]=r['fantasia']
            name_sources[r['codigo']]=r.get('fuente_fantasia','')
    members={}
    pending_groups=set()
    allowed_pending_groups=set(allowed_pending_groups)
    for a in actions+scheduled:
        g=a['group_id']
        if a in actions and not a['start']<=expected_date<=a['end']: raise ValueError(f'Wrong date: {a["id"]}')
        if g not in raw:
            if g not in allowed_pending_groups: raise ValueError(f'Missing verified group {g}: {a["id"]}')
            pending_groups.add(g)
            a['status']='scope_pending'
            continue
        members[g]=sorted(set(map(str,raw[g])))
    used={c for codes in members.values() for c in codes}
    unknown=used-set(clients)
    if unknown: raise ValueError(f'Unknown client codes: {sorted(unknown)}')
    # Publish only the code and commercial name for clients in a relevant verified group.
    clients={c: clients[c] for c in sorted(used)}
    name_sources={c: ('snapshot previo del repo' if 'previo' in fold(name_sources[c]).lower() else 'Chess ERP') for c in clients}
    comparison=[]
    manifest=source/'groups_manifest.json'
    if manifest.exists():
        details=read(manifest).get('groups',{})
        for g in members:
            d=details.get(g,{})
            if d.get('clients') is not None and d['clients']!=len(members[g]):
                raise ValueError(f'Group count differs from export manifest: {g}')
            comparison.append({'group_id':g,'description':d.get('description',''),'current':len(members[g]),'previous':d.get('previous_clients'),'added':d.get('added_since_snapshot'),'removed':d.get('removed_since_snapshot')})
    coverage=dict(action_catalog_complete=True,actions_total=len(expected),actions_verified=len(actions),groups_total=len(members)+len(pending_groups),groups_verified=len(members),actions_scope_verified=sum(a['status']=='verified' for a in actions),actions_scope_pending=sum(a['status']=='scope_pending' for a in actions))
    return dict(schema=2,complete=not pending_groups,as_of=expected_date,coverage=coverage,pending_group_ids=sorted(pending_groups),group_changes=comparison,scheduled_actions=scheduled,actions=sorted(actions,key=lambda a:int(a['id']),reverse=True),members=members,clients=clients,name_sources=name_sources)

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('source');p.add_argument('--as-of',default='2026-12-22');p.add_argument('--output',default='data/verified_actions.json');p.add_argument('--pending-group',action='append',default=[],help='Grupo sin alcance verificable; autorización explícita para publicar solo coberturas verificadas. Nunca se crea membresía vacía.');args=p.parse_args()
    result=build(args.source,args.as_of,args.pending_group)
    Path(args.output).write_text(json.dumps(result,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    print(result["coverage"], "clientes", len(result["clients"]), "pendientes",result["pending_group_ids"])
