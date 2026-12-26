"""Our session logs -> ContextBench's prediction format (PLAN-CB.md "How it is scored"; parse_custom-compatible records).
   python3 ops/contextbench-1220/convert.py ARM OUT.jsonl [--no-prefetch]
final context = exactly the <PATCH_CONTEXT> block the agent declared; steps = what the model was shown, in order:
step 0 = code Oko put in the first message (R only), then each read (the numbered lines returned), each grep hit line,
each Oko search result. Edits are not context. One record per bug of the 500 (a missing/thrown-out session = empty record)."""
import json,re,sys
from pathlib import Path
O=Path('/runs/contextbench-1220'); T=O/'validation/trials'
H=Path(__file__).resolve().parent; meta=json.loads((H/'meta.json').read_text())
def norm(p,ws):
    p=p.strip().strip('`"\'')
    if p.startswith(ws): p=p[len(ws):]
    i=p.find('/workspace/')
    if p.startswith('/') and i>=0 and '/validation/trials/' in p: p=p[i+11:]
    return p.lstrip('./') if not p.startswith('/') else p.lstrip('/')
def add(spans,f,lines):
    lines=sorted(set(lines))
    if not f or not lines: return
    a=b=lines[0]
    for x in lines[1:]:
        if x==b+1: b=x
        else: spans.setdefault(f,[]).append({'start':a,'end':b}); a=b=x
    spans.setdefault(f,[]).append({'start':a,'end':b})
HEAD=re.compile(r'^([^\s:`][^\s:]*):(\d+)-(\d+)\b')
def oko_text(text,ws):
    """Excerpts are 'path:start-end ...' headers followed by a fenced block of 'N<TAB>code' lines: count the lines actually shown."""
    spans={}; cur=None; infence=False; got=[]
    for line in text.split('\n'):
        if line.startswith('```'):
            if infence and cur: add(spans,cur,got)
            infence=not infence; got=[]; continue
        if infence:
            m=re.match(r'^(\d+)\t',line)
            if m: got.append(int(m.group(1)))
        else:
            m=HEAD.match(line)
            if m: cur=norm(m.group(1),ws)
    return spans
def step(spans): return {'files':sorted(spans),'spans':spans,'symbols':{}} if spans else None
def final_ctx(text,ws):
    ms=re.findall(r'<PATCH_CONTEXT>(.*?)</PATCH_CONTEXT>',text,re.S)
    if not ms: return None
    spans={}; cur=None
    for line in ms[-1].split('\n'):
        line=line.strip()
        if line.lower().startswith('file:'): cur=norm(line[5:],ws)
        elif line.lower().startswith('lines:') and cur:
            for a,b in re.findall(r'(\d+)\s*(?:-|–|to)\s*(\d+)',line[6:]): spans.setdefault(cur,[]).append({'start':int(a),'end':int(b)})
            for a in re.findall(r'(?<![\d-])(\d+)(?!\s*(?:-|–|to)\s*\d)(?![\d])',re.sub(r'\d+\s*(?:-|–|to)\s*\d+','',line[6:])): spans.setdefault(cur,[]).append({'start':int(a),'end':int(a)})
    return spans
def record(trial,arm,prefetch=True):
    ws=str(trial/'workspace')+'/'; steps=[]; last_text=''
    if arm=='R' and prefetch and (trial/'delivered-evidence.json').exists():
        sp={}
        for t in json.loads((trial/'delivered-evidence.json').read_text()):
            for f,v in oko_text(t,ws).items(): sp.setdefault(f,[]).extend(v)
        if step(sp): steps.append(step(sp))
    for l in (trial/'events.jsonl').open(errors='replace'):
        try: p=json.loads(l).get('part') or {}
        except Exception: continue
        if p.get('type')=='text' and p.get('text'): last_text=p['text'] if '<PATCH_CONTEXT>' in p['text'] or '<PATCH_CONTEXT>' not in last_text else last_text
        if p.get('type')!='tool': continue
        st=p.get('state') or {}; out=st.get('output') or ''; inp=st.get('input') or {}; tool=p.get('tool') or ''; sp={}
        if tool=='read' and '<type>file</type>' in out:
            add(sp,norm(inp.get('filePath',''),ws),[int(m) for m in re.findall(r'^(\d+): ',out,re.M)])
        elif tool=='grep':
            cur=None
            for line in out.split('\n'):
                if line.endswith(':') and not line.startswith(' '): cur=norm(line[:-1],ws)
                else:
                    m=re.match(r'^\s+Line (\d+):',line)
                    if m and cur: add(sp,cur,[int(m.group(1))])
        elif 'oko' in tool: sp=oko_text(out,ws)
        if step(sp): steps.append(step(sp))
    fin=final_ctx(last_text,ws)
    return steps,fin
def main():
    arm=sys.argv[1]; out=Path(sys.argv[2]); prefetch='--no-prefetch' not in sys.argv; rows=[]; stats=dict(sessions=0,declared=0,missing=0)
    for iid,m in sorted(meta.items()):
        trial=T/f'p1-{iid}-{arm}'; steps,fin,patch=[],None,''
        if (trial/'measured.json').exists():
            stats['sessions']+=1; steps,fin=record(trial,arm,prefetch)
            if (trial/'patch.json').exists(): patch=json.loads((trial/'patch.json').read_text()).get('model_patch','')
            if fin: stats['declared']+=1
        elif '--finished-only' in sys.argv: continue
        else: stats['missing']+=1
        fin=fin or {}
        rows.append(dict(instance_id=m['cb_id'],original_inst_id=iid,model_patch=patch,traj_data=dict(pred_steps=steps,pred_files=sorted(fin),pred_spans=fin)))
    out.write_text(''.join(json.dumps(r)+'\n' for r in rows)); print(arm,stats,'->',out,len(rows),'rows')
if __name__=='__main__': main()
