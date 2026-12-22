import unittest,json,tempfile
from pathlib import Path
from build_verified_snapshot import parse,build
from verified_discounts import applicable_actions,matching_clients,tier_at,action_rows,load_snapshot
ROW=['3688','CORE ESCALA 3 AS SUR','22/12/2026','31/12/2026','3096 - CORE ESCALA 3 AS SUR',['4397 - LATONES CORE SUR DIC26','3458 - Core Litro/Lata.'],[['35','69.99',3],['70','99.99',4],['100','700.99',5],['701','Sin Límite',.01]],'MENSUAL','700']
SECOND=['3660','7% DCTO DESDE 60BULTOS EN GATORADE','09/12/2026','31/12/2026','3199 - GC-100346282',['2838 - GTD 500'],[['30','Sin Límite',7]],'SIN ESPECIFICAR','']
THIRD=['3661','7% DESDE 60BULTOS EN GASEOSAS SS','09/12/2026','31/12/2026','3198 - GC-100346279',['2027 - LATAS TODOS','1231 - UNG 500cc'],[['30','Sin Límite',7]],'SIN ESPECIFICAR','']
FOURTH=['3554','PLAN VALUE 710 KT COSTA','07/10/2026','31/12/2026','3019 - K+T TOTAL PAIS',['4136 - BAJO CERO LATON','3360 - 1890 LATON'],[['1','200',13.5],['200.01','Sin Límite',0.01]],'MENSUAL','200']
FIFTH=['2797','ACCIÓN REGULAR INDIVIDUALES 18% DCT','20/11/2025','31/12/2026','2925 - MERCADO HOGAR',['1253 - INDIVIDUALES AGUAS'],[['1','Sin Límite',10]],'SIN ESPECIFICAR','']
class ExactActions(unittest.TestCase):
    def setUp(self):
        self.snapshot={'schema':2,'complete':True,'as_of':'2026-12-22','actions':[parse(ROW),parse(SECOND)],'members':{'3096':['4020'],'3199':['4020']},'clients':{'4020':'Gardelítos','4000':'Otro'}}
    def test_lookup(self):
        self.assertEqual(matching_clients(self.snapshot,'4020'),['4020'])
        self.assertEqual(matching_clients(self.snapshot,'gardelitos'),['4020'])
        self.assertEqual(matching_clients(self.snapshot,'402'),[])
    def test_scope(self):
        self.assertEqual(len(applicable_actions(self.snapshot,'4020','2026-12-22')),2)
        self.assertEqual(applicable_actions(self.snapshot,'4000','2026-12-22'),[])
        self.assertEqual(applicable_actions(self.snapshot,'4020','2027-01-01'),[])
        self.assertEqual(len(applicable_actions(self.snapshot,'4020','2026-12-21')),1)
    def test_scale(self):
        action=self.snapshot['actions'][0]
        for n,expected in [('34.99',[]),('35',['3']),('69.99',['3']),('70',['4']),('100',['5']),('700.99',['5']),('701',['0.01'])]:
            self.assertEqual([t['pct'] for t in tier_at(action,n)],expected)
        self.assertEqual(action['cap'],'700')
        self.assertEqual(self.snapshot['actions'][1]['tiers'][0]['min'],'30')
    def test_no_sum(self):
        rows=list(action_rows(self.snapshot,'2026-12-22'))
        self.assertEqual({r['accion_id'] for r in rows},{'3688','3660'})
        self.assertTrue(all(r['porcentaje_total'] <= .07 for r in rows))
    def test_erp_over_name(self):
        self.assertEqual(parse(SECOND)['tiers'][0]['min'],'30')
        self.assertEqual(parse(THIRD)['tiers'][0]['min'],'30')
        self.assertEqual(parse(FIFTH)['tiers'][0]['pct'],'10')
        self.assertEqual(parse(FOURTH)['group_id'],'3019')
        snap={'actions':[parse(FOURTH)],'members':{'3140':['4020'],'3019':['4000']}}
        self.assertEqual(applicable_actions(snap,'4020','2026-12-22'),[])
        self.assertEqual(applicable_actions(snap,'4000','2026-12-22')[0]['id'],'3554')
    def test_soft_drinks_core_not_beer(self):
        from verified_discounts import categories
        self.assertEqual(categories({'products':['4032 - CORE 3L']}), [('OTRAS','GRUPO DE PRODUCTOS')])
    def test_scheduled_not_active_until_start(self):
        row=ROW.copy();row[0]='3698';row[2]='23/12/2026'
        self.snapshot['scheduled_actions']=[parse(row)]
        self.assertNotIn('3698',[a['id'] for a in applicable_actions(self.snapshot,'4020','2026-12-22')])
        self.assertIn('3698',[a['id'] for a in applicable_actions(self.snapshot,'4020','2026-12-23')])
    def test_pending_scope_never_applies(self):
        pending=parse(['2800','ACCIÓN INDIVIDUALES MAYORISTAS','20/11/2025','31/12/2026','2996 - MAYORISTAS DISTRI AGUA',['1253 - INDIVIDUALES AGUAS'],[['10','Sin Límite',28]],'SIN ESPECIFICAR',''])
        pending['status']='scope_pending'
        self.snapshot['actions'].append(pending)
        self.snapshot['complete']=False
        self.snapshot['coverage']={'action_catalog_complete':True,'actions_total':3,'actions_verified':3,'groups_total':3,'groups_verified':2,'actions_scope_verified':2,'actions_scope_pending':1}
        self.snapshot['pending_group_ids']=['2996']
        from verified_discounts import validate_snapshot
        self.assertIs(validate_snapshot(self.snapshot),self.snapshot)
        for code in self.snapshot['clients']:
            self.assertNotIn('2800',[a['id'] for a in applicable_actions(self.snapshot,code,'2026-12-22')])
        self.assertNotIn('2800',[r['accion_id'] for r in action_rows(self.snapshot,'2026-12-22')])
        self.assertNotIn('2996',self.snapshot['members'])
        self.snapshot['members']['2996']=['4020']
        self.assertNotIn('2800',[a['id'] for a in applicable_actions(self.snapshot,'4020','2026-12-22')])
        with self.assertRaises(ValueError): validate_snapshot(self.snapshot)
    def test_fail_partial(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/'ids.json').write_text(json.dumps(['3688','3660']))
            (p/'first_verified.json').write_text(json.dumps([ROW]))
            with self.assertRaisesRegex(ValueError,'Incomplete'):
                build(p,'2026-12-22')
            (p/'verified.json').write_text(json.dumps({'schema':2,'complete':False}))
            with self.assertRaises(ValueError):load_snapshot(p/'verified.json')
if __name__=='__main__': unittest.main()
