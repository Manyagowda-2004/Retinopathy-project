import os
from pathlib import Path
candidates = []
for root, dirs, files in os.walk('.'):
    imgs = [f for f in files if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
    if len(imgs) >= 100:
        candidates.append((root, len(imgs)))
    for d in dirs:
        dn = d.lower()
        if dn in ('healthy','mild dr','moderate dr','proliferate dr','severe dr','mild','moderate','proliferate','severe'):
            full = os.path.join(root, d)
            try:
                cnt = len([f for f in os.listdir(full) if f.lower().endswith(('.jpg', '.jpeg', '.png'))])
            except Exception:
                cnt = 0
            candidates.append((full, cnt))

# dedupe & sort
seen = set(); out = []
for p,n in sorted(candidates, key=lambda x: -x[1]):
    if p not in seen:
        seen.add(p)
        out.append((p.replace('\\', '/'), n))

if not out:
    print('NO_CANDIDATE')
else:
    import json
    print(json.dumps(out[:20]))
