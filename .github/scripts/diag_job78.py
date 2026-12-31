import re,gzip,base64
p='/tmp/job.log'
raw=open(p,'rb').read().decode('utf-8','ignore')
raw=re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',raw)
lines=raw.splitlines()
with open('diag/run78_job_tail.txt','w') as f:
    f.write('\n'.join(l[-600:] for l in lines[-120:]))
pat=re.compile(r'(?i)(error:|fatal error|error [0-9]|\*\*\* |failed|failure|patch failed|no such file|undefined reference|unrecognized|implicit declaration|modpost)')
idx=[i for i,l in enumerate(lines) if pat.search(l)]
sel=[]
for i in idx[-200:]:
    a=max(0,i-2); b=min(len(lines),i+3)
    sel.append(f'---- line {i} ----')
    sel.extend(l[-600:] for l in lines[a:b])
with open('diag/run78_job_err.txt','w') as f:
    f.write('\n'.join(sel))
with open('diag/run78_job_status.txt','w') as f:
    f.write(f'bytes={len(raw)} lines={len(lines)} matches={len(idx)}\n')
    f.write('LAST_MATCHES\n')
    f.write('\n'.join(lines[i][-600:] for i in idx[-15:]) if idx else 'none')
st=[i for i,l in enumerate(lines) if 'speedtest-web' in l]
with open('diag/run78_job_speedtest.txt','w') as f:
    f.write(f'speedtest_refs={len(st)}\n')
    for i in st:
        f.write(f'REF line {i}: {lines[i][-500:]}\n')
    if st:
        i0=st[-1]
        a=max(0,i0-80); b=min(len(lines),i0+350)
        f.write(f'WINDOW {a}..{b}\n')
        f.write('\n'.join(lines[a:b]))
gz=gzip.compress('\n'.join(lines).encode())
with open('diag/run78_job_full.log.gz.b64','w') as f:
    f.write(base64.b64encode(gz).decode())
