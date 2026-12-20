"""Exercise the installed OpenCode CLI with a temporary home and a loopback-only model."""
import json
import os
from http.server import BaseHTTPRequestHandler
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import ThreadingHTTPServer

SCRIPTS = Path(__file__).resolve().parent
PROJECT = SCRIPTS.parents[1]
sys.path.insert(0, str(SCRIPTS / 'lidocaine/bonus/harness'))
from compare import PROBE, isolated_env, extract, save

sys.path.insert(0, str(SCRIPTS / 'solar-organic-synthesis-report'))
from solar_profile import MODEL, validate_config

SKILL_ID = 'lidocaine-final-report'
MESSAGE = 'Local transport test only. Read the project skill only.'


class Probe(BaseHTTPRequestHandler):
    """Respond with one read-only skill call, then a fixed acknowledgement."""

    def log_message(self, *args):
        pass

    def do_POST(self):
        server = self.server
        if self.path != '/v1/chat/completions' or self.headers.get('Authorization') != 'Bearer ' + server.token:
            return self.send_error(403)
        req = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        if req.get('model') != MODEL or req.get('reasoning_effort') != 'max':
            return self.send_error(400, 'Expected Solar Mini 4.5 MAX')
        messages = req['messages']
        meta = server.meta
        if not meta:
            context = json.dumps(messages[:-1], ensure_ascii=False)
            tools = req.get('tools', [])
            meta.update(model=MODEL, effort='max',
                        instructions='scripts/reproduce.py' in context and '리도카인 기말보고서' in context,
                        discovered=server.description in context + json.dumps(tools, ensure_ascii=False),
                        skill_tool=any(t.get('function', {}).get('name') == 'skill' for t in tools),
                        packet_present=MESSAGE in str(messages[-1]))
            call = dict(name='skill', arguments=json.dumps({'id': SKILL_ID}))
            delta = dict(role='assistant', tool_calls=[dict(index=0, id='call_probe', type='function', function=call)])
            reason = 'tool_calls'
        else:
            meta['loaded'] = any(m['role'] == 'tool' and server.heading in str(m['content']) for m in messages)
            delta, reason = dict(role='assistant', content=PROBE), 'stop'
        self.send_response(200)
        self.send_header('Content-Type','text/event-stream')
        self.end_headers()
        for chunk, end in ((delta, None), ({}, reason)):
            event = dict(id='chatcmpl-probe', object='chat.completion.chunk', model=MODEL,
                         choices=[dict(index=0, delta=chunk, finish_reason=end)])
            self.wfile.write(('data: ' + json.dumps(event) + '\n\n').encode())
        self.wfile.write(b'data: [DONE]\n\n')


def check():
    config = json.loads((PROJECT/'.opencode/opencode.json').read_text('utf-8-sig'))
    validate_config(config)
    provider = config['providers']['upstage']
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp, ThreadingHTTPServer(('127.0.0.1', 0), Probe) as server:
        home = Path(temp)
        project = home / 'project'
        project.mkdir()
        server.token = secrets.token_hex(20)
        server.meta = {}
        wrapper = PROJECT / '.opencode/skills' / SKILL_ID / 'SKILL.md'
        lines = wrapper.read_text('utf8').splitlines()
        server.description = next(line.removeprefix('description: ') for line in lines if line.startswith('description: '))
        server.heading = next(line[2:] for line in lines if line.startswith('# '))
        env = isolated_env(home)
        env['UPSTAGE_API_KEY'] = server.token
        provider['settings']['baseURL'] = f'http://127.0.0.1:{server.server_port}/v1'
        (project/'.opencode').mkdir()
        save(project/'.opencode/opencode.json', config)
        for name in ('skill/SKILL.md', f'.opencode/skills/{SKILL_ID}/SKILL.md'):
            (project/name).parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(PROJECT/name, project/name)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            cli = 'opencode.cmd' if os.name == 'nt' else 'opencode'
            result = subprocess.run([cli, 'run', '--standalone', '--archived', '--title', 'Offline probe',
                                     '--format', 'json'], cwd=project, env=env, input=MESSAGE.encode(),
                                    capture_output=True, timeout=35)
        finally:
            server.shutdown()
        meta = server.meta
        print(json.dumps(meta, ensure_ascii=False))
        if result.returncode or extract(result.stdout.decode('utf8','replace')) != PROBE:
            print(result.stderr.decode('utf8','replace')[-400:].replace(server.token,'[local]'))
            raise RuntimeError('OpenCode loopback probe failed')
        if meta.get('effort') != 'max' or not all(meta.get(k) for k in ('instructions','discovered','skill_tool','packet_present','loaded')):
            raise RuntimeError('OpenCode did not expose the requested skill or MAX settings')
        print('OpenCode project discovery and MAX request verified locally.')


if __name__ == '__main__':
    check()
