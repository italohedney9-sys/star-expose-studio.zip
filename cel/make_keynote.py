"""Rebuild keynote_template.html from keynote_src.html (inserts the PROPS line art shared with lux3_template.html)."""
import re, os
d = os.path.dirname(os.path.abspath(__file__))
lux = open(f'{d}/lux3_template.html').read()
m = re.search(r"const P='[^\n]*\nconst PROPS=\{.*?\n\};", lux, re.S)
open(f'{d}/keynote_template.html', 'w').write(open(f'{d}/keynote_src.html').read().replace('/*PROPS*/', m.group(0)))
print('keynote_template.html rebuilt')
