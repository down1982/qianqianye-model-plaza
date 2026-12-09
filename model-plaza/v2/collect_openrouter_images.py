"""Normalize saved public Images endpoints; never infer price from the chat catalog."""
import argparse, json
from pathlib import Path
from token_scope import build_image_rows
p=argparse.ArgumentParser()
p.add_argument('capture_dir',type=Path); p.add_argument('at')
a=p.parse_args()
models={'or-gem.json':'google/gemini-3.1-flash-image','or-gpt.json':'openai/gpt-5.4-image-2'}
rows=[]
for f,m in models.items():
    x=build_image_rows(json.loads((a.capture_dir/f).read_text()),m,a.at)
    if not x:
        raise ValueError(f'No verified image-token quote: {m}')
    rows.extend(x)
print(json.dumps(rows,ensure_ascii=False,indent=2))
