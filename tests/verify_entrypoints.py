"""Local test of all three actual Streamlit entry points (temporary copies)."""
import argparse,json,shutil,sys,tempfile
from pathlib import Path
from streamlit.testing.v1 import AppTest
from build_verified_snapshot import parse
from test_verified import ROW

def run(root,group):
    snap={'schema':2,'complete':True,'as_of':'2026-12-22','actions':[parse(ROW)],'members':{'3096':['4020']},'clients':{'4020':'Gardelítos','4000':'Otro'}}
    pending=parse(['2800','ACCIÓN INDIVIDUALES MAYORISTAS','20/11/2025','31/12/2026','2996 - MAYORISTAS DISTRI AGUA',['1253 - INDIVIDUALES AGUAS'],[['10','Sin Límite',28]],'SIN ESPECIFICAR',''])
    pending['status']='scope_pending'
    snap['actions'].append(pending)
    snap['complete']=False
    snap['pending_group_ids']=['2996']
    snap['coverage']={'action_catalog_complete':True,'actions_total':2,'actions_verified':2,'groups_total':2,'groups_verified':1,'actions_scope_verified':1,'actions_scope_pending':1}
    with tempfile.TemporaryDirectory() as d:
        base=Path(d)
        paths=[(root,base/'canonical','app.py','data'),(group,base/'groups','app.py','data/processed'),(group,base/'groups','consulta_cliente.py','data/processed')]
        for src,dst,script,data in paths:
            if not dst.exists(): shutil.copytree(src,dst,ignore=shutil.ignore_patterns('.git','__pycache__'))
            target=dst/data/'verified_actions.json';target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(snap))
            sys.path.insert(0,str(dst))
            sys.modules.pop('verified_discounts',None)
            import verified_discounts
            verified_discounts.today=lambda:'2026-12-22'
            at=AppTest.from_file(str(dst/script),default_timeout=30).run()
            assert not at.exception,at.exception
            assert any('Alcance pendiente de verificación' in w.value and '2996' in w.value for w in at.warning)
            assert any('Ver acciones con alcance pendiente' in e.label for e in at.expander)
            for q in ['4020','gardelitos']:
                at.text_input[0].set_value(q)
                for b in at.button:
                    if b.label in ('Consultar','Consultar descuento'):
                        b.click();break
                at.run()
                assert not at.exception,at.exception
                assert any('4020' in x.value for x in at.header)
                assert any('3688' in x.label and '35' in x.label for x in at.expander)
                assert any('0,01%' in str(t.value) for t in at.table)
                assert any('28%' in str(t.value) for t in at.table)
                assert not any('2800' in e.label for e in at.expander)
            print('PASS',src/script)
            sys.path.remove(str(dst))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('group_app');a=p.parse_args(); run(Path(__file__).resolve().parents[1],Path(a.group_app).resolve())
