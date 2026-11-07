import json,urllib.parse,urllib.request
q='process_start_time_seconds{job="instances"}'
a={'query':q,'start':1793963164,'end':1793963282,'step':1}
data=json.load(urllib.request.urlopen('http://127.0.0.1:19090/api/v1/query_range?'+urllib.parse.urlencode(a)))
open('/home/sbse/lab3/runs/d2-heal/prometheus/prior-window-start-times.json','w').write(json.dumps({'request':a,'response':data},indent=2)+'\n')
print([(x['metric'].get('instance'),len(set(v for t,v in x['values']))) for x in data['data']['result']])
