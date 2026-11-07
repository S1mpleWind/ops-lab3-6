import json
p='/home/sbse/lab3/review/o5/c1-stats.jsonl'
r=json.loads(open(p).readline());print('time',r['time']);print('\n'.join(r.get('raw_csv','').splitlines()[:5])[:3000]);print('error',r.get('error'))
