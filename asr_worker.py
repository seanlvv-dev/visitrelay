import json,sys,wave
from vosk import Model,KaldiRecognizer,SetLogLevel
SetLogLevel(-1)
model=Model(sys.argv[2]);w=wave.open(sys.argv[1],'rb');r=KaldiRecognizer(model,16000);r.SetWords(True);words=[]
while True:
 b=w.readframes(4000)
 if not b:break
 if r.AcceptWaveform(b):words.extend(json.loads(r.Result()).get('result',[]))
words.extend(json.loads(r.FinalResult()).get('result',[]));print(json.dumps(words))
