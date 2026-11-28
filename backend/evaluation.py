"""Optional local model benchmark; no personal data or external AI service."""
import argparse,json
from backend.discovery import classify
from backend.normalize import key
CASES=[
 ('Album: Alibaug _18',['Alibaug']),
 ('Album: Bangalore-Mysore-Coorg',['Bengaluru','Mysuru','Coorg']),
 ('Calendar | Office standup | Pune | 2025-01-01',[]),
 ('Gmail | Hotel booking in Jaipur | Travel date 2025-02-03',['Jaipur']),
 ('Calendar | dentist appointment | Mumbai',[]),
 ('Album: Tawang trek',['Tawang']),
 ('Gmail | marketing offer for Paris hotels',[]),
 ('Calendar | vacation in Kochi | 2025-03-01',['Kochi'])]
def score(expected,predicted):
 from backend.normalize import normalize
 canon=lambda x:key(normalize({'name':x})['name'])
 a={canon(x) for x in expected};b={canon(x) for x in predicted}
 return len(a&b),len(b-a),len(a-b)
def evaluate(model):
 tp=fp=fn=0;details=[]
 for evidence,expected in CASES:
  predicted=[r['name'] for r in classify([evidence],model)]
  a,b,c=score(expected,predicted);tp+=a;fp+=b;fn+=c
  details.append(dict(evidence=evidence,expected=expected,predicted=predicted))
 precision=tp/max(1,tp+fp);recall=tp/max(1,tp+fn)
 return dict(model=model,precision=precision,recall=recall,f1=2*precision*recall/max(1e-12,precision+recall),cases=details)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--model',default='llama3.2:3b');a=p.parse_args();print(json.dumps(evaluate(a.model),indent=2))
