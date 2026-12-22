"""Acceptance test for the final (not synthetic) snapshot."""
import json,sys
from pathlib import Path
from verified_discounts import load_snapshot,matching_clients,applicable_actions,action_rows
path=Path(sys.argv[1]) if len(sys.argv)>1 else Path('data/verified_actions.json')
snapshot=load_snapshot(path)
assert len(snapshot['actions'])==147
assert len({a['id'] for a in snapshot['actions']})==147
assert len(snapshot['clients'])==2158
assert set(snapshot['clients'])=={c for members in snapshot['members'].values() for c in members}
assert all(isinstance(v,str) for v in snapshot['clients'].values())
assert snapshot['coverage']['actions_verified']==147
assert snapshot['coverage']['groups_total']==54
assert snapshot['coverage']['groups_verified']==53
assert snapshot['coverage']['actions_scope_verified']==144
assert snapshot['coverage']['actions_scope_pending']==3
assert snapshot['complete'] is False
assert snapshot['pending_group_ids']==['2996'] and '2996' not in snapshot['members']
assert {a['id'] for a in snapshot['actions'] if a['status']=='scope_pending'}=={'2800','2801','2802'}
assert all(a['start']<=snapshot['as_of']<=a['end'] for a in snapshot['actions'])
by_id={a['id']:a for a in snapshot['actions']}
assert by_id['3688']['group_id']=='3096'
assert [(t['min'],t['max'],t['pct']) for t in by_id['3688']['tiers']]==[('35','69.99','3'),('70','99.99','4'),('100','700.99','5'),('701',None,'0.01')]
assert by_id['3660']['tiers'][0]['min']=='30'
assert by_id['3661']['tiers'][0]['min']=='30'
assert by_id['3554']['group_id']=='3019'
assert by_id['2797']['tiers'][0]['pct']=='10'
for aid in ('3688','3660','3661','3554','2797'):
    action=by_id[aid]
    members=snapshot['members'][action['group_id']]
    assert members
    first=members[0]
    assert first in matching_clients(snapshot,first)
    if snapshot['clients'][first]: assert first in matching_clients(snapshot,snapshot['clients'][first])
    assert aid in [a['id'] for a in applicable_actions(snapshot,first,snapshot['as_of'])]
    nonmember=next((c for c in snapshot['clients'] if c not in members),None)
    if nonmember: assert aid not in [a['id'] for a in applicable_actions(snapshot,nonmember,snapshot['as_of'])]
scheduled=snapshot.get('scheduled_actions',[])
assert len(scheduled)==1 and scheduled[0]['id']=='3698' and scheduled[0]['group_id']=='3019'
member=snapshot['members']['3019'][0]
assert '3698' not in [a['id'] for a in applicable_actions(snapshot,member,'2026-12-22')]
assert '3698' in [a['id'] for a in applicable_actions(snapshot,member,'2026-12-23')]
rows=list(action_rows(snapshot,snapshot['as_of']))
assert not {'2800','2801','2802'} & {r['accion_id'] for r in rows}
for code in snapshot['clients']:
    assert not {'2800','2801','2802'} & {a['id'] for a in applicable_actions(snapshot,code,snapshot['as_of'])}
print(f"147 acciones; {len(snapshot['members'])} grupos; {len(snapshot['clients'])} clientes; {len(set((r['cliente'],r['accion_id']) for r in rows))} pares cliente-acción; {sum(not n for n in snapshot['clients'].values())} clientes sin fantasía informada.")
