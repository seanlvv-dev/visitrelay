"""Freeze real recognition for the bundled synthetic sample-record gallery."""
import json, os, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
import server

clips = []
for sample in ('timing', 'access', 'medicine', 'hearing'):
    result = subprocess.run(
        [os.environ['VOSK_PYTHON'], str(root / 'asr_worker.py'),
         str(root / 'web' / 'samples' / (sample + '.wav')), os.environ['VOSK_MODEL']],
        capture_output=True, check=True, timeout=55,
        env={**os.environ, 'OMP_NUM_THREADS': '1', 'OPENBLAS_NUM_THREADS': '1'})
    words = json.loads(result.stdout)
    clips.append({'id': sample, 'words': words, 'segments': server.groups(words),
                  'audio_sha256': server.digest((root / 'web/samples' / (sample + '.wav')).read_bytes())})
output = {'model': 'vosk-model-small-en-us-0.15',
          'generated_utc': datetime.now(timezone.utc).isoformat(),
          'notice': 'Real precomputed recognition of bundled synthetic audio. Gallery reviews and conversations are illustrative, not real patient activity.',
          'clips': clips}
(root / 'web/samples/recognized.json').write_text(json.dumps(output, indent=2), encoding='utf-8')
print(json.dumps([{'sample': c['id'], 'segments': c['segments']} for c in clips], indent=2))
