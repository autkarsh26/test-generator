"""Safely merge agent requirements into backend requirements.txt by creating a backup and writing a merged file.

Usage: from backend folder run `python scripts/merge_requirements.py`
This will create `requirements.txt.bak` and `requirements_merged_final.txt`.
"""
from pathlib import Path

base = Path(__file__).resolve().parent
req = base.parent / 'requirements.txt'
agent = base.parent / 'requirements_merged.txt'

bak = req.with_suffix('.txt.bak')
out = base.parent / 'requirements_merged_final.txt'

if not req.exists():
    print('Original requirements.txt not found at', req)
    raise SystemExit(1)
if not agent.exists():
    print('Agent requirements not found at', agent)
    raise SystemExit(1)

print('Creating backup:', bak)
req.replace(bak)

with open(bak, 'r', encoding='utf-8', errors='ignore') as f:
    original = f.read()
with open(agent, 'r', encoding='utf-8') as f:
    added = f.read()

merged = original + '\n\n# Agent dependencies merged below\n' + added

with open(out, 'w', encoding='utf-8') as f:
    f.write(merged)

print('Wrote merged file to', out)
print('If the merged file looks good, replace the original requirements.txt with this file.')
