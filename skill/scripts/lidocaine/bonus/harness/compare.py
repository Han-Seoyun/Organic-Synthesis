"""Run a single-turn, fixed-evidence comparison. Default is a local transport test."""
import argparse
import hashlib
import json
import os
import secrets
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import score

ROOT = (Path(__file__).resolve().parents[4] / 'references/lidocaine/bonus/harness')
MODEL = 'solar-pro4-260806'
NAMES = ('pi', 'feynman', 'opencode')
PROBE = '{"local_transport_test":true}'


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')


def packet():
    score.validate_frozen_inputs(score.load_json(ROOT/'expected.json'))
    names = ['solar-bundle.json','inputs/hashes.json','inputs/run_manifest.json',
             'inputs/comparison.csv','inputs/yields/summary.csv',
             'inputs/drfp_yield/metrics.json','inputs/synthex/status.json']
    content = (ROOT/'prompt.md').read_text(encoding='utf-8-sig')
    content += '\nAll required files follow inline. Use only these data. Do not invoke tools.\n'
    for name in names:
        content += f'\nFILE skill/lidocaine/{name}\n' + (ROOT.parents[1]/name).read_text(encoding='utf-8-sig')
    return content.strip() + '\nEND OF INPUT. Respond only with the requested JSON object.'


class Relay(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        s = self.server
        s.meta.setdefault("paths",[]).append(self.path.split("?")[0])
        if self.headers.get('Authorization') != 'Bearer ' + s.token or self.path != '/v1/chat/completions':
            return self.send_error(403)
        req = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        source = req['messages'][-1]['content']
        text = source if isinstance(source, str) else ''.join(x.get('text','') for x in source)
        same = s.packet == text.strip().replace('\r\n','\n')
        s.meta.update(model=req.get('model'), packet_present=same, user_chars=len(text),
                      system_chars=sum(len(str(m['content'])) for m in req['messages'] if m['role']=='system'),
                      tool_count=len(req.get('tools',[])),roles=[m['role'] for m in req['messages']])
        if req.get('model') != MODEL or not same or s.used:
            return self.send_error(400, 'Unexpected model, changed evidence or repeated call')
        s.used = True
        s.meta['messages_sha256'] = hashlib.sha256(json.dumps(req['messages'],sort_keys=True).encode()).hexdigest()
        answer = PROBE
        if s.live:
            # No tools, follow-up turns or hidden title requests are sent upstream.
            messages=[]
            for message in req['messages']:
                value=message['content']
                if isinstance(value,list):
                    value=''.join(part.get('text','') for part in value)
                messages.append({'role':message['role'],'content':value})
            body = dict(model=MODEL, messages=messages, stream=False, reasoning_effort='max')
            if s.structured:
                body.update(temperature=0.15, response_format={'type':'json_object'})
            else:
                body['max_tokens'] = 4096
            s.meta['effort'] = body['reasoning_effort']
            if any(m['role'] not in ('system','user') for m in body['messages']):
                return self.send_error(400,'Unexpected message role')
            call = urllib.request.Request('https://api.upstage.ai/v1/chat/completions',
                data=json.dumps(body).encode(), headers={'Content-Type':'application/json',
                'Authorization':'Bearer '+os.environ['UPSTAGE_API_KEY']})
            try:
                with urllib.request.urlopen(call, timeout=540) as response:
                    result = json.load(response)
                s.meta.update(returned_model=result.get('model'), usage=result.get('usage'))
                item=result['choices'][0]
                used=any(item['message'].get(k) for k in ('reasoning','reasoning_content')) or bool((result['usage'].get('completion_tokens_details') or {}).get('reasoning_tokens'))
                s.meta.update(effort='max',verified=used,finish=item['finish_reason'])
                if not used or item['finish_reason']!='stop' or result['model'] not in (MODEL,'solar-pro-4-260806'):
                    raise ValueError('Incomplete Solar output')
                answer = result['choices'][0]['message']['content']
                if not isinstance(answer,str) or not answer.strip():
                    raise ValueError('Empty response')
            except Exception as e:
                s.meta['provider_error'] = getattr(e,'code',type(e).__name__)
                return self.send_error(400,'Upstage request failed')
        s.answer = answer
        self.send_response(200)
        self.send_header('Content-Type','text/event-stream')
        self.end_headers()
        for delta,finish in [({'role':'assistant','content':answer},None),({},'stop')]:
            event = dict(id='chatcmpl-harness', object='chat.completion.chunk', created=int(time.time()),
                         model=MODEL, choices=[dict(index=0,delta=delta,finish_reason=finish)])
            self.wfile.write(('data: '+json.dumps(event)+'\n\n').encode())
        self.wfile.write(b'data: [DONE]\n\n')


def isolated_env(home):
    env={k:v for k,v in os.environ.items() if not k.upper().endswith(('_KEY','_TOKEN','_SECRET','_PASSWORD'))}
    for key in list(env):
        if key.upper().startswith('OPENCODE_'):
            del env[key]
    env.update(HOME=str(home), USERPROFILE=str(home), FEYNMAN_HOME=str(home),
               XDG_CONFIG_HOME=str(home/'config'),XDG_DATA_HOME=str(home/'data'),
               XDG_CACHE_HOME=str(home/'cache'),XDG_STATE_HOME=str(home/'state'),
               PI_OFFLINE='1', FEYNMAN_TELEMETRY='0',
               PI_SKIP_VERSION_CHECK='1', NO_COLOR='1', OPENCODE_DISABLE_AUTOUPDATE='1',
               OPENCODE_DISABLE_MODELS_FETCH='1')
    return env


def command(name, home, s):
    env = isolated_env(home)
    base=f'http://127.0.0.1:{s.server_port}/v1'
    agent=home/('.feynman' if name=='feynman' else '.pi')/'agent'
    env.update(PI_CODING_AGENT_DIR=str(agent), LOCAL_HARNESS_KEY=s.token)
    model='upstage/'+MODEL
    if name=='opencode':
        config={'provider':{'upstage':{'npm':'@ai-sdk/openai-compatible','name':'Upstage',
                'options':{'baseURL':base,'apiKey':s.token},
                'models':{MODEL:{'name':'Solar Pro 4','limit':{'context':128000,'output':4096}}}}},
                'enabled_providers':['upstage'],'permission':'deny'}
        save(home/'opencode.json',config)
        return ['opencode.cmd','run','--standalone','--archived','--title','Lidocaine','--format','json','--model',model],env
    save(agent/'models.json',{'providers':{'upstage':{'baseUrl':base,'api':'openai-completions',
         'apiKey':s.token,'models':[{'id':MODEL,'name':'Solar Pro 4',
         'contextWindow':128000,'maxTokens':4096}]}}})
    for path in [Path('C:/Program Files/Git/bin/bash.exe'), Path.home()/'miniconda3/Library/usr/bin/bash.exe',
                 Path('C:/Ruby40-x64/msys64/usr/bin/bash.exe')]:
        if path.exists():
            save(agent/'settings.json',{'shellPath':str(path)})
            env['PATH']=str(path.parent)+os.pathsep+env['PATH']
            break
    args=[name+'.cmd','--model',model,'--no-session','--mode','json']
    if name=='pi':
        args.extend(['--no-tools','--no-extensions','--no-skills','--no-context-files','-p'])
    return args,env


def extract(log):
    parts = []
    for line in log.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get('type') == 'text':
            parts.append(event['part']['text'])
        elif event.get('type') == 'message_end' and event['message']['role'] == 'assistant':
            parts.extend(item['text'] for item in event['message']['content'] if item['type']=='text')
    return ''.join(parts).strip()


def run(name, content, out, live, paper=False, *, structured=False):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp, ThreadingHTTPServer(('127.0.0.1',0),Relay) as s:
        home=Path(tmp)
        s.structured=paper or structured
        s.token, s.live, s.packet, s.answer, s.used=secrets.token_hex(20),live,content,None,False
        s.meta={'harness':name,'live':live,'input_sha256':hashlib.sha256(content.encode()).hexdigest()}
        cmd,env=command(name,home,s)
        threading.Thread(target=s.serve_forever,daemon=True).start()
        start=time.monotonic()
        try:
            result=subprocess.run(cmd,input=content.encode(),capture_output=True,cwd=tmp,env=env,timeout=600 if live else 45)
            log=result.stdout.decode('utf8','replace').replace(s.token,'[local]')
            err=result.stderr.decode('utf8','replace').replace(s.token,'[local]')
            s.meta.update(exit_code=result.returncode,seconds=round(time.monotonic()-start,2))
            (out/(name+'.events.jsonl')).write_text(log,encoding='utf8')
            if err:
                (out/(name+'.stderr.txt')).write_text(err,encoding='utf8')
            answer=extract(log)
            ok=result.returncode==0 and s.answer is not None and answer==s.answer.strip()
            if not ok:
                print(name,err[-420:],log[-350:])
            if answer and live:
                (out/(name+'.json')).write_text(answer,encoding='utf8')
        except (OSError,subprocess.TimeoutExpired) as e:
            ok=False
            s.meta['error']=str(e)
        finally:
            s.shutdown()
        s.meta['ok']=ok
        save(out/(name+'.meta.json'),s.meta)
        print(s.meta,flush=True)
        return ok


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--live',action='store_true')
    parser.add_argument('--only',choices=NAMES)
    args=parser.parse_args()
    if args.live and not os.getenv('UPSTAGE_API_KEY'):
        sys.exit('UPSTAGE_API_KEY missing')
    content=packet()
    out=ROOT.parents[4]/'results/lidocaine/harness'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    print(out,flush=True)
    names=[args.only] if args.only else NAMES
    results=[run(n,content,out,args.live) for n in names]
    if not all(results):
        sys.exit(1)
    if args.live:
        check=subprocess.run([sys.executable,str(Path(__file__).with_name('score.py')),*[str(out/(n+'.json')) for n in names]],capture_output=True)
        (out/'scores.json').write_bytes(check.stdout)
        print(check.stdout.decode('utf8','replace'))
        sys.exit(check.returncode)
