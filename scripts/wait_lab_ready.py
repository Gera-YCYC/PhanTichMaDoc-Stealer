"""Bounded readiness wait after starting the VM and local model; no sample is analyzed."""
import argparse
import json
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from stealer_agent.transport import OllamaClient, ToolClient

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--config', type=Path, default=Path('config/host.example.json'))
parser.add_argument('--token-file', choices=['config/lab.token', 'private/win10/lab.token'], default='config/lab.token')
parser.add_argument('--manifest', nargs='+', help='Verified manifest identities from the selected local store')
args=parser.parse_args()
cfg=json.loads((ROOT/args.config).read_text(encoding='utf-8-sig'))
cfg['timeout_s']=15 if args.token_file == 'private/win10/lab.token' else 3
token=(ROOT/args.token_file).read_text().strip()
timeout_seconds = 240  # First GPU discovery may take minutes on a cold drive.
deadline = time.monotonic() + timeout_seconds
error=None
while time.monotonic()<deadline:
    try:
        model=OllamaClient(cfg).inspect()
        if args.manifest and model['digest'] not in args.manifest:
            raise SystemExit('Ollama served a different model manifest from the selected store.')
        ToolClient(cfg,token).inspect()
        print('READY: local '+model['tag']+' and isolated VM tools')
        break
    except Exception as exc:
        error=type(exc).__name__
        time.sleep(1)
else:
    raise SystemExit(f'Lab not ready after {timeout_seconds} seconds ({error}). Inspect model/service logs; no sample was run.')
