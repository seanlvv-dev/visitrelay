"""Frozen synthetic ASR check; not a clinical validation dataset."""
import json,re,time,subprocess,os,wave
from pathlib import Path
ROOT=Path(__file__).parent
def tokens(s):return re.findall(r"[a-z0-9]+",s.lower())
def distance(a,b):
 row=list(range(len(b)+1))
 for i,x in enumerate(a,1):
  nxt=[i]
  for j,y in enumerate(b,1):nxt.append(min(nxt[-1]+1,row[j]+1,row[j-1]+(x!=y)))
  row=nxt
 return row[-1]
def main():
 data=json.loads((ROOT/'web/samples/manifest.json').read_text(encoding='utf-8-sig'));out=[]
 for clip in data:
  if clip['id']=='visit':continue
  start=time.monotonic();p=subprocess.run([os.environ['VOSK_PYTHON'],str(ROOT/'asr_worker.py'),str(ROOT/'web/samples'/(clip['id']+'.wav')),os.environ['VOSK_MODEL']],capture_output=True,check=True,timeout=60)
  words=json.loads(p.stdout);hyp=' '.join(w['word'] for w in words);ref=tokens(clip['text']);got=tokens(hyp);edits=distance(ref,got)
  out.append({'id':clip['id'],'reference':clip['text'],'hypothesis':hyp,'reference_words':len(ref),'word_errors':edits,'wer':round(edits/len(ref),4),
              'seconds':round(time.monotonic()-start,3),'confidence_mean':round(sum(w['conf'] for w in words)/max(len(words),1),4),
              'negation_expected':[t for t in ref if t in ('not','no','never')],'negation_recognized':[t for t in got if t in ('not','no','never')]})
 report={'model':'vosk-model-small-en-us-0.15','synthesis':'Microsoft Zira Desktop; Windows built-in TTS; 16 kHz mono PCM WAV',
  'split':'visit is UI development fixture; timing/access/medicine/hearing frozen before model evaluation, no model tuning',
  'metric':'micro WER = sum Levenshtein word errors / total reference words; lowercase alphanumeric tokens',
  'clips':out,'aggregate_wer':round(sum(x['word_errors'] for x in out)/sum(x['reference_words'] for x in out),4),
  'limitations':'Four short synthetic recordings, one TTS voice, no real patients/accents/noise. Not clinical validation; confidence is not correctness. A typed reference is a non-AI oracle, not a practical speech recognition baseline.'}
 (ROOT/'web/evaluation.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
