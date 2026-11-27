"""AI-assisted course UI. Every result comes from the existing ChainMaker CMC.

Configuration contains public account addresses and SDK file locations only.
Private keys stay in the existing VM configuration; they are never returned.
"""
import base64
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import threading
import time
import uuid
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)
cfg = json.loads(Path(os.environ.get('WSDDD_CONFIG','runtime.json')).read_text(encoding='utf8'))
for name in ['owner','recipient']:
    if not re.fullmatch(r'[0-9a-f]{40}',cfg['accounts'][name]) or int(cfg['accounts'][name],16)==0:
        raise ValueError('runtime.json requires the actual nonzero certificate-derived '+name+' address')
if not Path(cfg['cmc']).is_file() or not Path(cfg['sdk_config']).is_file():
    raise FileNotFoundError('Actual VM CMC and SDK configuration are required')
evidence = Path(cfg['evidence_directory'])
evidence.mkdir(parents=True, exist_ok=True)
lock = threading.Lock()
methods = {
    'mint':('Mint',False,('to','tokenId','categoryName','metadata')),
    'category':('CreateOrSetCategory',False,('categoryName','categoryURI')),
    'approve':('SetApproval',False,('to','tokenId','isApproval')),
    'transfer':('TransferFrom',False,('from','to','tokenId')),
    'burn':('Burn',False,('tokenId',)),
    'owner':('OwnerOf',True,('tokenId',)),
    'uri':('TokenURI',True,('tokenId',)),
    'metadata':('TokenMetadata',True,('tokenId',)),
    'balance':('BalanceOf',True,('account',)),
    'supply':('TotalSupply',True,()),
}

def execute(method, read, params, signer='owner'):
    if method=='CreateOrSetCategory':
        params={'category':json.dumps(params,ensure_ascii=False,separators=(',',':'))}
    ident = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')+'-'+uuid.uuid4().hex[:8]
    args = [cfg['cmc'],'client','contract','user','get' if read else 'invoke',
            '--contract-name='+cfg['contract'], '--method='+method,
            '--params='+json.dumps(params,ensure_ascii=False,separators=(',',':')),
            '--enable-cert-hash=false','--sdk-conf-path='+cfg.get('sdk_configs',{'owner':cfg['sdk_config']})[signer], '--timeout=60']
    if not read: args.append('--sync-result=true')
    return execute_command(ident,args)

def execute_command(ident,args):
    started = datetime.now(timezone.utc).isoformat(); timer = time.perf_counter()
    with lock:
        try:
            p = subprocess.run(args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=65)
            raw,rc = p.stdout,p.returncode
        except subprocess.TimeoutExpired as e: raw,rc=(e.stdout or b'')+b'\nTIMEOUT\n',124
    elapsed = round(time.perf_counter()-timer,6)
    text = re.sub(r'\x1b\[[0-9;]*m','',raw.decode('utf8',errors='replace'))
    parsed = None
    try: parsed,_ = json.JSONDecoder().raw_decode(text[text.index('{'):])
    except (ValueError,json.JSONDecodeError): pass
    parsed_dict = parsed if isinstance(parsed,dict) else {}
    ok = rc==0 and isinstance(parsed,dict) and parsed_dict.get('code',0)==0
    result = parsed_dict.get('contract_result')
    result = result if isinstance(result,dict) else {}
    ok = ok and result.get('code',0)==0
    if 'block-by-height' in args:
        block = parsed_dict.get('block')
        ok = ok and isinstance(block,dict) and isinstance(block.get('header'),dict)
    else:
        ok = ok and isinstance(parsed_dict.get('contract_result'),dict)
    decoded = ''
    if result.get('result'):
        try: decoded=base64.b64decode(result['result']).decode('utf8')
        except (ValueError,UnicodeDecodeError): decoded='[binary result, see evidence]'
    record = {'id':ident,'team':'wsddd','command':shlex.join(args),'started_utc':started,
              'finished_utc':datetime.now(timezone.utc).isoformat(),'elapsed_seconds':elapsed,
              'exit_code':rc,'raw_sha256':hashlib.sha256(raw).hexdigest(),'response':parsed,'success':ok}
    (evidence/(ident+'.log')).write_bytes(raw)
    (evidence/(ident+'.json')).write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
    view = {'success':ok,'evidence_id':ident,'started_utc':started,'elapsed_seconds':elapsed,
            'tx_id':parsed.get('tx_id') if isinstance(parsed,dict) else None,
            'block_height':parsed.get('tx_block_height') if isinstance(parsed,dict) else None,
            'result':decoded,'message':result.get('message') or (parsed.get('message') if isinstance(parsed,dict) else text[-1000:])}
    if isinstance(parsed,dict) and 'block' in parsed: view['header']=parsed['block']['header']
    return view

@app.get('/')
def index(): return render_template('index.html',contract=cfg['contract'],accounts=cfg['accounts'])

@app.get('/api/status')
def status():
    ident='status-'+uuid.uuid4().hex[:12]
    view=execute_command(ident,[cfg['cmc'],'query','block-by-height','--enable-cert-hash=false','--sdk-conf-path='+cfg['sdk_config']])
    view.update(team='wsddd',contract=cfg['contract'],accounts=cfg['accounts'])
    return jsonify(view),200 if view['success'] else 502

@app.post('/api/nfa/<operation>')
def nfa(operation):
    if operation not in methods:return jsonify(success=False,message='Unknown operation'),404
    method,read,required=methods[operation]
    signer=request.args.get('signer','owner')
    if signer not in cfg.get('sdk_configs',{'owner':cfg['sdk_config']}):
        return jsonify(success=False,message='Unknown local signing account'),400
    data=request.get_json(silent=True)
    if not isinstance(data,dict):return jsonify(success=False,message='JSON object required'),400
    if set(data)!=set(required):return jsonify(success=False,message='Required fields: '+', '.join(required)),400
    if any(not isinstance(v,str) or len(v)>4096 for v in data.values()):return jsonify(success=False,message='String fields only, at most 4096 bytes'),400
    view=execute(method,read,data,signer)
    view['signer']=signer
    return jsonify(view),200 if view['success'] else 502

if __name__=='__main__': app.run(host=cfg.get('host','127.0.0.1'),port=cfg.get('port',18080),debug=False)
