"""Optional local OMX discovery probe. No real model, report command or API key."""
import json
import os
import shutil
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENTRY = Path('.agents/skills/lidocaine-final-report/SKILL.md')


class Probe(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        context = json.dumps(body['input'], ensure_ascii=False).replace(chr(92) * 2, '/').replace(chr(92), '/')
        self.server.checks = {
            'project': 'skill/scripts/reproduce.cmd --generate' in context and 'skill/scripts/reproduce.cmd --setup' in context,
            'skill': 'lidocaine-final-report/SKILL.md' in context,
        }
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream')
        self.end_headers()
        message = dict(id='msg_local', type='message', role='assistant',
                       content=[dict(type='output_text', text='offline-ok')])
        events = [('response.created', dict(response=dict(id='resp_local'))),
                  ('response.output_item.done', dict(item=message)),
                  ('response.completed', dict(response=dict(id='resp_local', status='completed')))]
        for kind, extra in events:
            data = json.dumps(dict(type=kind, **extra))
            self.wfile.write(f'event: {kind}\ndata: {data}\n\n'.encode())


def main():
    cli = shutil.which('omx.cmd' if os.name == 'nt' else 'omx')
    if not cli:
        raise SystemExit('Install Oh-My-Codex for this optional check.')
    files = {name: ROOT / name for name in (ENTRY, Path('AGENTS.md'), Path('README.md'), Path('skill/SKILL.md'))}
    if 'skill/SKILL.md' not in files[Path('AGENTS.md')].read_text('utf-8-sig'):
        raise SystemExit('AGENTS.md must point to skill/SKILL.md')
    with tempfile.TemporaryDirectory(prefix='omx-probe-') as tmp, ThreadingHTTPServer(('127.0.0.1', 0), Probe) as server:
        repo = Path(tmp) / 'repo'
        home = Path(tmp) / 'cli'
        home.mkdir()
        for name, source in files.items():
            (repo / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, repo / name)
        if not ((repo / ENTRY).parent / '../../../skill/SKILL.md').samefile(repo / 'skill/SKILL.md') or '../../../skill/SKILL.md' not in files[ENTRY].read_text('utf-8-sig'):
            raise SystemExit('Broken skill link')
        subprocess.run(['git','init','-q'], cwd=repo, check=True)
        base = f'http://127.0.0.1:{server.server_port}/v1'
        env = {k:v for k,v in os.environ.items() if not k.upper().startswith(('OPENAI','CODEX','OMX','UPSTAGE'))}
        env.update(CODEX_HOME=str(home), OPENAI_BASE_URL=base, OPENAI_API_KEY='local-test-only',
                   OMX_STATE_DIR=str(repo / '.omx/state'), NO_PROXY='localhost,127.0.0.1')
        (home / 'config.toml').write_text(
            'model_provider="probe"\n[model_providers.probe]\nname="probe"\nwire_api="responses"\n'
            f'base_url="{base}"\nrequest_max_retries=0\n', encoding='utf8')
        server.checks = {}
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            result = subprocess.run([cli,'exec','--ephemeral','--sandbox','read-only','offline-probe'],
                                    cwd=repo, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=45)
        finally:
            server.shutdown()
        print(json.dumps(server.checks))
        if result.returncode or b'offline-ok' not in result.stdout or not server.checks or not all(server.checks.values()):
            raise SystemExit('OMX discovery probe failed. Check CLI and project instructions.')
        print('Verified OMX project instructions and local skill discovery.')


if __name__ == '__main__':
    main()
