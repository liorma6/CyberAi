from pathlib import Path
Path("runs").mkdir(exist_ok=True)
from test_cloud import request
import json,os
from unittest.mock import patch
os.environ.pop("EVIDENCESOC_FREE_AI",None)
d={}
def get(path):
 status,data=request(path)
 assert status==200
 d[path]=data
 return data
q=get('/api/cases')
for n in [1,11]:
 row=q['cases'][n-1]
 print(row)
 path='/api/cases/'+row['case_id']
 a=get(path)
 with patch('cloud.runtime.urlopen',side_effect=AssertionError('external call')):
  status,error=request(path+'/briefing','POST',action='review')
 print(status,error)
 assert status==503 and get(path)==a
 d[path+'/briefing']=error
 print([(a['case']['sources'][i]['line'],i) for i in a['case']['timeline']])
json.dump(d,open('runs/fixtures.json','w'))
