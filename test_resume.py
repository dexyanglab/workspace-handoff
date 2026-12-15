import os, json, tempfile
from pathlib import Path
from types import SimpleNamespace

import resume as r
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    r.HOMES=[root/'one',root/'two']
    for i in range(4):
        folder=r.HOMES[i%2]/'sessions'
        folder.mkdir(parents=True,exist_ok=True)
        cwd=Path.cwd() if i!=2 else root/Path.cwd().name
        items=[('session_meta',dict(id='current-thread' if i==3 else str(i),cwd=str(cwd))),('event_msg',dict(type='user_message',message='测试 token=secret')),('response_item',dict(type='function_call_output',output='forbidden')),('event_msg',dict(type='agent_message',message='好'*18000))]
        (folder/f'rollout-test-{i}.jsonl').write_bytes(b''.join(json.dumps(dict(type=t,payload=p)).encode()+b'\n' for t,p in items)+b'{')
    os.environ['CODEX_THREAD_ID']='current-thread'
    args=SimpleNamespace(id=None,archived=False,offset=0,before=None)
    assert {s['id'] for s in r.run(args)['sessions']}=={'0','1'}
    args.id='1'
    result=r.run(args)
    assert len(result['history'])==16000
    args.before=result['next_before']
    body=r.run(args)['history']
    assert '测试' in body and 'secret' not in body and 'forbidden' not in body
    print('PASS')
