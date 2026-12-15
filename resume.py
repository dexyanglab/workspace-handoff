"""Local read-only Codex conversation handoff. Standard library only."""
import argparse
import json
import os
from pathlib import Path
import re
import sys

USER = Path.home()
HOMES = [USER / ".codex", USER / "Codex-Instance2" / "codex-home"]
if os.getenv("CODEX_HOME"):
    HOMES.append(Path(os.environ["CODEX_HOME"]))

def key(path):
    return os.path.normcase(os.path.realpath(path))

def redact(s):
    s = re.sub(r"(?i)\b(?:sk-[\w-]{12,}|gh[pousr]_\w{12,}|bearer\s+\S+)", "[redacted]", s)
    return re.sub(r'''(?i)((?:password|api[_-]?key|token|密码|密钥)["']?\s*[:=：]\s*["']?)[^\s"',}]+''', r"\1[redacted]", s)

def decode(line):
    try:
        rec = json.loads(line)
        if isinstance(rec, dict) and isinstance(rec.get('payload'), dict):
            return rec['type'], rec['payload'], rec.get('timestamp','')
    except (ValueError, KeyError):
        pass
    return '', {}, ''

def find(workspace, archived, exclude):
    seen = set()
    for home in dict.fromkeys(HOMES):
        for folder in (['sessions','archived_sessions'] if archived else ['sessions']):
            for f in (home / folder).rglob('rollout-*.jsonl'):
                if f.is_symlink() or exclude and exclude in f.name:
                    continue
                try:
                    with f.open('rb') as src:
                        typ, meta, _ = decode(src.readline())
                    ident = meta.get('id','')
                    cwd = meta.get('cwd')
                    if typ != 'session_meta' or not ident or ident == exclude or ident in seen:
                        continue
                    if not cwd or not os.path.isabs(cwd) or key(cwd) != key(workspace):
                        continue
                    if 'subagent' in str(meta.get('source','')).lower():
                        continue
                    seen.add(ident)
                    yield ident, f
                except (OSError, ValueError, TypeError):
                    continue

def messages(f):
    events, fallback = [], []
    with f.open('rb') as src:
        for line in src:
            typ, p, when = decode(line)
            dest = events
            kind = p.get('type')
            if typ == 'event_msg' and kind in ('user_message','agent_message'):
                role = kind.split('_')[0]
                body = p.get('message')
            else:
                if typ == 'event_msg' and kind == 'item_completed':
                    item = p.get('item') or {}
                    role = {'UserMessage':'user','AgentMessage':'agent'}.get(item.get('type'))
                elif typ == 'response_item' and kind == 'message':
                    dest = fallback
                    item = p
                    role = {'user':'user','assistant':'agent'}.get(p.get('role'))
                else:
                    continue
                if not role:
                    continue
                body = '\n'.join(c.get('text','') for c in item.get('content',[]) if isinstance(c,dict)
                                 and c.get('type','').lower() in ('text','input_text','output_text'))
                if dest is fallback and body.lstrip().startswith(('<environment_context>', '# AGENTS.md', '<permissions instructions>', '<subagent_notification>', '<turn_aborted>', '<skills_instructions>')):
                    continue
            if isinstance(body,str) and body.strip():
                dest.append((when,role,body.strip()))
    return events if any(m[1]=='user' for m in events) else fallback

def run(args):
    rows = []
    for ident, f in find(Path.cwd(), args.archived, os.getenv('CODEX_THREAD_ID')):
        if args.id and ident != args.id:
            continue
        try:
            msgs = messages(f)
        except OSError:
            continue
        users = [s for _,role,s in msgs if role=='user']
        if not users:
            continue
        if args.id:
            transcript = '\n'.join(f'[{t}] {r} > {redact(s)}' for t,r,s in msgs)
            end = len(transcript) if args.before is None else min(len(transcript),max(0,args.before))
            start = max(0,end-16000)
            return dict(id=ident,next_before=start or None,history=transcript[start:end])
        rows.append(dict(id=ident,time=msgs[-1][0],first=redact(users[0])[:90],last=redact(users[-1])[:120]))
    rows.sort(key=lambda row:row['time'],reverse=True)
    return dict(workspace=str(Path.cwd()),count=len(rows),sessions=rows[args.offset:args.offset+8])

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser()
    parser.add_argument('--id')
    parser.add_argument('--archived',action='store_true')
    parser.add_argument('--offset',type=int,default=0)
    parser.add_argument('--before',type=int)
    print(json.dumps(run(parser.parse_args()),ensure_ascii=False))
