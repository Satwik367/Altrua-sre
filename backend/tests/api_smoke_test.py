"""End-to-end test of the Altrua SRE API.

Start the backend on a FRESH database first (rename aether_enterprise.db so a new one
is created), then run one of:

    python tests/api_smoke_test.py runbook   # Ollama not running
    python tests/api_smoke_test.py mock      # backend started with OLLAMA_MOCK=true
    python tests/api_smoke_test.py llm       # Ollama running (checks only the generic steps)

Set BASE_URL if the backend is not on http://127.0.0.1:8000.
"""
import urllib.request, urllib.parse, json, os, time, sys
B=os.getenv('BASE_URL','http://127.0.0.1:8000')+'/api/v1'
STRICT_LLM=os.getenv('STRICT_LLM')=='1'  # scripted-answer checks used only with the test stand-in server
def call(method,path,token=None,data=None,form=False,headers=None):
    h=dict(headers or {})
    if token: h['Authorization']='Bearer '+token
    body=None
    if data is not None:
        if form: body=urllib.parse.urlencode(data).encode()
        else: body=json.dumps(data).encode(); h['Content-Type']='application/json'
    r=urllib.request.Request(B+path,data=body,method=method,headers=h)
    try:
        with urllib.request.urlopen(r,timeout=300) as x: c=x.status; out=x.read()
    except urllib.error.HTTPError as e: c=e.code; out=e.read()
    try: out=json.loads(out)
    except Exception: pass
    return c,out
def tok(e,p):
    c,o=call('POST','/auth/login',data={'username':e,'password':p},form=True); assert c==200,(e,c,o); return o['access_token']
res=[]
def check(name,cond,detail=''):
    res.append((name,bool(cond))); print(('PASS' if cond else 'FAIL'),name,detail if not cond else '')
def wait_done(tok_,iid,limit=600):
    for _ in range(limit*4):
        inc=[i for i in call('GET','/incidents/',tok_)[1] if i['id']==iid][0]
        if inc['analysis_status']!='pending': return inc
        time.sleep(0.25)
    return inc
mode=sys.argv[1]
A=tok('admin@altrua.local','admin123'); O=tok('operator@altrua.local','ops123'); V=tok('viewer@altrua.local','view123')
c,st=call('GET','/ai/status',A); print('AI status:',st); check('ai status mode == '+mode, st['mode']==mode, st)
check('runbooks indexed = 10', st['runbooks_indexed']==10)
if not call('GET','/cloud/servers',A)[1]:
    c,o=call('POST','/cloud/credentials',A,{'provider':'aws','access_key':'AKIAEXAMPLE','secret_key':'x'}); check('admin adds credential',c==200,o)
check('operator sees shared fleet', len(call('GET','/cloud/servers',O)[1])>=3)
check('viewer cannot inject chaos (403)', call('POST','/incidents/chaos?fault_type=cpu',V)[0]==403)
check('unknown fault type (400)', call('POST','/incidents/chaos?fault_type=zzz',O)[0]==400)
out={}
for ft in ['cpu','mem','net','node_crash']:
    c,inc=call('POST',f'/incidents/chaos?fault_type={ft}',O); check(f'chaos {ft} created pending',c==200 and inc['analysis_status']=='pending',inc)
    d=wait_done(O,inc['id']); out[ft]=d
    print(f"   {ft}: source={d['analysis_source']} action={d['action']} conf={d['confidence']} approved={d['validation_approved']} rag_ms={d['rag_ms']} total_ms={d['analysis_ms']} runbooks={d['runbook_sources']}")
    for r in d['validation_reasons']: print('      reason:',r[:110])
    check(f'{ft} analysis done', d['analysis_status']=='done')
    check(f'{ft} has playbook text', bool(d['playbook_content'] and d['playbook_content'].strip().startswith('---')), d['playbook_content'][:80] if d['playbook_content'] else None)
exp={'cpu':'high_cpu.md','mem':'high_memory.md','net':'high_latency.md','node_crash':'server_down.md'}
for ft in exp: check(f'{ft} top runbook is {exp[ft]}', out[ft]['runbook_sources'] and out[ft]['runbook_sources'][0].startswith(exp[ft]), out[ft]['runbook_sources'])
if mode=='llm' and STRICT_LLM:
    check('cpu: LLM decision accepted, action RESTART_SERVICE', out['cpu']['analysis_source']=='llm' and out['cpu']['action']=='RESTART_SERVICE' and out['cpu']['validation_approved'])
    check('cpu: fenced JSON parsed, confidence 0.87', out['cpu']['confidence']==0.87)
    check('cpu: approval forced on risky action', out['cpu']['approval_required'] is True and any('requires human approval' in r for r in out['cpu']['validation_reasons']))
    check('mem: low confidence forced ESCALATE', out['mem']['action']=='ESCALATE' and any('below threshold' in r for r in out['mem']['validation_reasons']))
    check('net: destructive playbook rejected -> ESCALATE', out['net']['action']=='ESCALATE' and out['net']['validation_approved'] is False and 'rm -rf' not in out['net']['playbook_content'])
    check('node_crash: FAILOVER', out['node_crash']['action']=='FAILOVER')
if mode=='runbook':
    check('cpu: source runbook, action from runbook RESTART_SERVICE, no confidence', out['cpu']['analysis_source']=='runbook' and out['cpu']['action']=='RESTART_SERVICE' and out['cpu']['confidence'] is None)
    check('net: action from runbook SCALE_OUT', out['net']['action']=='SCALE_OUT')
    check('node_crash: action from runbook FAILOVER', out['node_crash']['action']=='FAILOVER')
if mode=='mock':
    check('cpu: source mock', out['cpu']['analysis_source']=='mock')
# execution + roles + audit
iid=out['cpu']['id']
check('viewer cannot execute (403)', call('POST',f'/incidents/{iid}/execute',V)[0]==403)
c,o=call('POST',f'/incidents/{iid}/execute',O); print('   execute cpu ->',c,o.get('mode'),o.get('message'))
check('operator executes: honest mode reported', c==200 and o['mode'] in ('simulated','acknowledged','ansible'))
check('execute twice (400)', call('POST',f'/incidents/{iid}/execute',O)[0]==400)
c,o=call('POST',f"/incidents/{out['node_crash']['id']}/execute",O); print('   execute node_crash ->',c,o.get('mode'),o.get('message'))
check('node crash without GCP key: simulated, says so', c==200 and o['mode']=='simulated' and 'No GCP' in o['message'])
check('execute unknown (404)', call('POST','/incidents/nope/execute',O)[0]==404)
# webhook + dedup
srv=call('GET','/cloud/servers',A)[1][0]
payload={"alerts":[{"status":"firing","fingerprint":"fp-disk-1","labels":{"alertname":"DiskFull","severity":"critical","instance":srv['public_ip']+":9100","job":"node"},"annotations":{"summary":"Disk usage is 97% on /","description":"no space left on device"},"startsAt":"2026-10-06T10:00:00Z"},{"status":"resolved","labels":{"alertname":"X"}}]}
c,o=call('POST','/alerts/webhook',data=payload); print('   webhook ->',c,o); check('webhook creates 1 incident, ignores resolved', c==200 and o['created']==1 and o['ignored']==1)
d=wait_done(A,o['incident_ids'][0]); print(f"   DiskFull: source={d['analysis_source']} action={d['action']} runbooks={d['runbook_sources']} server={d['server']['instance_id'] if d['server'] else None}")
check('webhook incident matched to server and disk_full runbook', d['server'] and d['runbook_sources'] and d['runbook_sources'][0].startswith('disk_full.md'))
if mode=='llm' and STRICT_LLM: check('DiskFull: playbook outside allowlist rejected', d['validation_approved'] is False and d['action']=='ESCALATE')
c,o=call('POST','/alerts/webhook',data=payload); check('duplicate alert skipped', o['created']==0 and o['duplicates_skipped']==1, o)
check('webhook bad body (400)', call('POST','/alerts/webhook',data={"x":1})[0]==400)
# profile, audit, stats
c,o=call('GET','/users/me',V); check('GET /users/me', c==200 and o['role']=='viewer')
c,o=call('PATCH','/users/me',V,{'full_name':'Viewer Renamed'}); check('PATCH /users/me saves', c==200 and call('GET','/users/me',V)[1]['full_name']=='Viewer Renamed')
check('invalid role rejected', call('POST','/users/',A,{'email':'x@y.z','password':'p','full_name':'n','role':'root'})[0]==400)
c,au=call('GET','/incidents/audit',A); print('   audit entries:',len(au),[a['action'] for a in au][:6]); check('audit log written', len(au)>=6 and any(a['action'].startswith('EXECUTE') for a in au) and any(a['action'].startswith('CHAOS') for a in au))
c,stats=call('GET','/incidents/stats',A); print('   stats:',stats); check('stats endpoint', c==200 and stats['resolved']>=2 and stats['avg_runbook_search_ms'] is not None)
check('no-token rejected (401)', call('GET','/incidents/')[0]==401)
bad=[n for n,ok in res if not ok]; print(f"\n{mode}: {len(res)-len(bad)}/{len(res)} passed", 'FAILED: '+str(bad) if bad else '')
