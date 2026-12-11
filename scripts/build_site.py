from pathlib import Path
import re, json, shutil, html
import markdown
from jinja2 import Environment, FileSystemLoader, select_autoescape
root=Path(__file__).resolve().parents[1]
dist=root/'dist'
if dist.exists(): shutil.rmtree(dist)
(dist/'reports').mkdir(parents=True)
shutil.copytree(root/'assets',dist/'assets')
env=Environment(loader=FileSystemLoader(root/'templates'),autoescape=select_autoescape(['html']))
items=[]
for p in sorted((root/'reports').glob('*.md'),reverse=True):
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',p.stem): continue
    raw=p.read_text(encoding='utf-8')
    if not raw.strip(): raise ValueError(f'Empty report: {p.name}')
    title=next((s[2:] for s in raw.splitlines() if s.startswith('# ')),p.stem)
    # Escape raw HTML before Markdown conversion; reports are public text.
    safe=raw.replace('<','&lt;').replace('>','&gt;')
    safe=re.sub(r'\]\(\s*(?:javascript|data|vbscript):[^)]*\)','](#)',safe,flags=re.I)
    body=markdown.markdown(safe,extensions=['tables','fenced_code','sane_lists'])
    item=dict(date=p.stem,title=title,url=f'reports/{p.stem}.html',text=raw)
    items.append(item)
    (dist/item['url']).write_text(env.get_template('report.html').render(item=item,body=body,base='../'),encoding='utf-8')
    shutil.copyfile(p,dist/'reports'/p.name)
if not items: raise ValueError('No dated reports')
for name in ['index.html','archive.html']:
    (dist/name).write_text(env.get_template('index.html').render(items=items,base='./',archive=name=='archive.html'),encoding='utf-8')
(dist/'search-index.json').write_text(json.dumps(items,ensure_ascii=False),encoding='utf-8')
for item in items:
    assert (dist/item['url']).stat().st_size>0
print(f'Built {len(items)} reports')
