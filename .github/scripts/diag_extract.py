import json, re

try:
    d = json.load(open('/tmp/jobs.json'))
    with open('diag/run78_jobs.txt', 'w') as f:
        for j in d.get('jobs', []):
            f.write(f"{j.get('databaseId')}\t{j.get('name')}\t{j.get('status')}\t{j.get('conclusion')}\n")
except Exception as e:
    open('diag/run78_jobs.txt', 'w').write('parse error: ' + repr(e) + '\n')

lines = open('/tmp/failed.log', 'r', errors='ignore').read().splitlines()
with open('diag/run78_tail.txt', 'w') as f:
    f.write('\n'.join(l[-500:] for l in lines[-200:]))

pat = re.compile(r'error:|ERROR:|Error [0-9]|failed to build|FAILED|failed!|Patch failed|can.t find|No such file|not found|fatal:|undefined reference|unrecognized|implicit declaration|modpost:|make.*\*\*\*')
match = [l for l in lines if pat.search(l)]
with open('diag/run78_err.txt', 'w') as f:
    f.write('\n'.join(l[-500:] for l in match[-500:]))
