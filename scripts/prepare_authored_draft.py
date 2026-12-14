#!/usr/bin/env python3
"""Create a new unreviewed front draft binding an operator-authored duration plan.

Uses the existing native renderer, assessment and duration validator. Does not
edit protected producers, carry approvals, lock text, or call external services.
"""
import argparse
import json
from pathlib import Path
import re
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'TOOLCHAIN/SYSTEM/scripts/python'))
import front_common as C, front_text as T, front_safety as S, front_research as R
from v31_gate_receipts import private_project
from authored_draft_policy import PLACEHOLDERS, validate_authored_policy


def _packaging_guard(path):
    import re as _re
    m=_re.search(r'e(\d+)-', str(path))
    if m and int(m.group(1))>=21:
        p=Path(path)
        cands=[p/'packaging.md',p.parent/'packaging.md'] if p.suffix=='' else [p.parent/'packaging.md']
        if not any(c.exists() for c in cands):
            raise SystemExit('packaging before research: packaging.md required from E21')

def prepare(project_path,spec_path,plan_path):
    _packaging_guard(project_path)
    root=private_project(project_path);c=C.project(root)
    C.require(not c.get('authoritative',{}).get('script'),'Locked authoritative script: do not replace')
    S.require_consent(root);R.require_research(root)
    spec=C.load(spec_path);plan=C.load(plan_path)
    folder='FRONT/draft-'+spec['revision'];target=root/folder
    C.require(not target.exists(),'Revision exists; never overwrite')
    C.require(folder!=c.get('front_draft',{}).get('directory'),'Use a fresh revision')
    raw,rows,changes=T.render(spec,c['run_key'])
    C.require(not changes,'Input must match native narration exactly; fix mechanical changes in spec')
    spine=spec.get('editorial',{}).get('spine',{}).get('who_paid',{}).get('sentence_id')
    validate_authored_policy(rows, spine, plan)
    report=T.assess(root,c,spec,raw,rows)
    with tempfile.TemporaryDirectory(prefix='authored-plan-') as td:
        script=Path(td)/'script.md';script.write_bytes(raw);script.with_suffix('.duration-plan.json').write_bytes(C.encode(plan));native=T.duration_preflight(script)
    C.require(native['status']=='PASS','Invalid authored plan: '+str(native))
    report['native_text_lock_preflight']=native
    C.require(not report['errors'],'Draft assessment failed: '+str(report['errors']))
    binding={'duration_plan_sha256':C.sha(C.encode(plan)),'script_sha256':C.sha(raw),'ledger_sha256':c['front_ledger']['sha256'],'spec_sha256':C.sha(C.encode(spec)),'report_sha256':C.sha(C.encode(report))}
    C.require(native['duration_plan_sha256']==binding['duration_plan_sha256'],'Plan encoding mismatch')
    packet={'schema':'timeledger.owner-stage-packet.v1','stage':'text','bindings':binding,'producer_id':spec['producer_id'],'questions':{k:{'result':None,'reason':None} for k in T.HUMAN},'notes':'Judge real source/ledger/script content and authored duration plan. No automatic PASS. Warnings require explicit review. Owner is independent of producer agent.'}
    files={'script.md':raw,'spec.json':C.encode(spec),'RETENTION_REPORT.json':C.encode(report),'MECHANICAL_DIFF.json':C.encode({'changes':changes,'approval':'NONE','semantic_edit':False}),'script.duration-plan.json':C.encode(plan),'OWNER_REVIEW_PACKET.json':C.encode(packet),'README.md':b'# Draft stage\n\nMECHANICAL_PASS_REQUIRES_OWNER_REVIEW\n\nFull owner review and independent B audit remain required. No approval is carried.\n'}
    action=C.publish_dir(target,files)
    c['title']=spec['title'];c['front_draft']={'directory':folder,**binding};C.atomic(root/'PROJECT.json',C.encode(c))
    T.current(root)
    return S.finish_stage(root,'draft',{'action':action,'directory':folder,'report':report,'owner_review_ready':True,'scope':'New authored plan structurally bound; independent owner/B review required; no approval created'})

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project',required=True);p.add_argument('--spec',required=True);p.add_argument('--plan',required=True);a=p.parse_args()
    try:print(json.dumps(prepare(a.project,a.spec,a.plan),ensure_ascii=False,indent=2));return 0
    except (ValueError,OSError,KeyError,TypeError) as e:print('BLOCKED:',e,file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
