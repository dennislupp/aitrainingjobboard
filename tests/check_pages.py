from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET

urls = {node.text for node in ET.parse('site/sitemap.xml').findall('.//{*}loc')}
for slug in ['mercor-vs-micro1','ai-training-jobs-under-10-hours']:
    assert 'https://aitrainingjobboard.com/'+slug+'/' in urls
count = 0
for path in Path('site').rglob('index.html'):
    page = path.read_text(encoding='utf8')
    if '/growth.js' not in page:
        continue
    assert page.count('property="og:image"') == 1, path
    for script in re.findall('<script>(.*?)</script>', page, re.S):
        subprocess.run(['node','--check'], input=script,text=True,check=True)
    for row in re.findall('<tr>(.*?)</tr>',page,re.S):
        if 'class="ap"' in row:
            count += 1
            assert 'data-company=' in row
            assert ('copy-role' in row) == ('data-company="Micro1"' not in row), (path,row[:100])
assert count > 0
print('Validated', count, 'generated application rows')
