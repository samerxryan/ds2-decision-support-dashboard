from app import create_app
app = create_app()
c = app.test_client()
r = c.get('/api/v1/auth/csrf')
tok = r.get_json()['csrf_token']
r = c.post('/api/v1/auth/login', json={'email':'chef@ds2.demo','password':'Demo1234!'}, headers={'X-CSRF-Token': tok})
print('login', r.status_code, r.get_json().get('user',{}).get('full_name'))
tok = r.get_json().get('csrf_token', tok)
r = c.get('/api/v1/dashboard'); print('dash', r.status_code); d=r.get_json(); print(d['summary'])
r = c.get('/api/v1/projects'); print('projects', r.status_code, len(r.get_json()['data']))
pid = [p for p in r.get_json()['data'] if p['name'].startswith('Portail')][0]['id']
for path in [f'/api/v1/projects/{pid}/dashboard', f'/api/v1/projects/{pid}/schedule/gantt', f'/api/v1/projects/{pid}/schedule/pert', f'/api/v1/projects/{pid}/report-summary', f'/api/v1/projects/{pid}/costs', f'/api/v1/projects/{pid}/decisions', f'/api/v1/projects/{pid}/activity']:
    rr = c.get(path); print(path, rr.status_code)
p = c.get(f'/api/v1/projects/{pid}/schedule/pert').get_json(); print('pert', p['computable'], p['project_duration_days'], 'critical', len(p['critical_task_ids']), p['warnings'])
m = c.get(f'/api/v1/projects/{pid}/dashboard').get_json()['metrics']; print('progress', m['progress']['value'], 'late', m['late_tasks']['count'], 'budget', m['budget']['variance'], m['budget']['consumption_percent'], 'quality', m['quality']['rate'])
g = c.get(f'/api/v1/projects/{pid}/schedule/gantt').get_json(); print('gantt rows', len(g['rows']), g['range_start'], g['range_end'])
