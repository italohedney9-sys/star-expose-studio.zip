"""Story JSON -> narration audio (Kokoro) + render config + mixed audio.
Usage: python3 build.py stories/<slug>.json [voice]
Outputs work/<slug>/cfg.json and work/<slug>/mix.wav
"""
import sys, os, json, re, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from icons import ICONS
from kokoro_onnx import Kokoro

story = json.load(open(sys.argv[1]))
VOICE = sys.argv[2] if len(sys.argv) > 2 else story.get('voice', 'af_heart')
SPEED, SR = 1.12, 24000
TTS = os.environ.get('TTS_DIR', os.path.expanduser('~/tts'))
k = Kokoro(f'{TTS}/kokoro-v1.0.onnx', f'{TTS}/voices-v1.0.bin')
work = os.path.join(HERE, 'work', story['slug']); os.makedirs(work, exist_ok=True)

def card(c):
    if c['t'] == 'A':
        return {'t': 'A', 'label': c['label'], 'strip': c['strip'], 'icon': ICONS.get(c.get('icon', 'silhouette_question'), c.get('icon', ''))}
    if 'html' in c: return {'t': 'B', 'hazard': c.get('hazard', False), 'html': c['html']}
    if 'list' in c:  # checklist card
        rows = '<br>'.join(f'✔ {x}' for x in c['list'])
        return {'t': 'B', 'hazard': c.get('hazard', False), 'html':
            f'<div style="font-size:54px;color:#f2c14e;letter-spacing:2px;margin-bottom:24px">{c.get("small","")}</div>'
            f'<div style="font-size:60px;line-height:1.4;text-align:left;white-space:nowrap">{rows}</div>'}
    small = c.get('small', '')
    return {'t': 'B', 'hazard': c.get('hazard', False), 'html':
        (f'<div style="font-size:52px;color:#f2c14e;letter-spacing:2px">{small}</div>' if small else '') +
        f'<div style="font-size:150px;line-height:1;color:#f2c14e;margin:10px 0">{c["big"]}</div><div style="font-size:54px;line-height:1.15">{c.get("sub","")}</div>'}

def trim(a, thr=0.008):
    idx = np.where(np.abs(a) > thr)[0]
    return a if len(idx) == 0 else a[max(0, idx[0]-240): idx[-1]+1200]

def chunks(text):
    out, cur = [], []
    for w in text.split():
        cur.append(w)
        if len(cur) >= 3 or re.search(r'[.,?!]$', w): out.append(' '.join(cur)); cur = []
    if cur: out.append(' '.join(cur))
    return out

segs = [tuple(s) for s in story['segs']] + [(story['cta'][0], None, None, None, None)]
audio, beats, caps = [np.zeros(int(SR*0.35), np.float32)], [], []
t, cta_at = 0.35, None
for text, top, big, cid, scale in segs:
    a, _ = k.create(text, voice=VOICE, speed=SPEED, lang='en-us'); a = trim(a.astype(np.float32)); d = len(a)/SR
    if top is None: cta_at = t - 0.2
    else: beats.append(dict(t=round(max(0, t-0.2), 3), top=top, big=big, card=cid, scale=scale or 1))
    cs = chunks(text); tot = sum(len(c)+2 for c in cs); acc = 0
    bigw = set(re.sub(r'[^A-Z0-9+ ]', ' ', (big or '').upper()).split())
    for c in cs:
        st = t + d*acc/tot; acc += len(c)+2; en = t + d*acc/tot
        ws = [{'w': w.upper(), 'g': bool((b := re.sub(r'[^A-Za-z0-9+]', '', w).upper()) and (b in bigw or b.isdigit()))} for w in c.split()]
        caps.append(dict(t0=round(st, 3), t1=round(en, 3), ws=ws, cta=top is None))
    audio += [a, np.zeros(int(SR*0.28), np.float32)]; t += d + 0.28
dur = t + 0.9; audio.append(np.zeros(int(SR*0.9), np.float32))
v = np.concatenate(audio); v = v/max(1e-6, np.abs(v).max())*0.9

cfg = dict(out=story['slug'], glyph=story.get('glyph', '?'), dur=round(dur, 2), ctaAt=round(cta_at, 2),
           cards={k2: card(c) for k2, c in story['cards'].items()}, beats=beats, caps=caps, cta=story['cta'][1:3])
json.dump(cfg, open(f'{work}/cfg.json', 'w'))

# mix: narration + low bed + pulse + whooshes on beat changes
n = len(v); tt = np.arange(n)/SR; rng = np.random.default_rng(3)
bed = 0.035*np.sin(2*np.pi*55*tt)*(0.6+0.4*np.sin(2*np.pi*0.25*tt)) + 0.02*np.sin(2*np.pi*82.4*tt)*(0.6+0.4*np.sin(2*np.pi*0.17*tt+1))
pulse = np.zeros(n)
for s in range(0, n, SR):
    L = min(int(SR*0.18), n-s); pulse[s:s+L] += 0.09*np.sin(2*np.pi*48*np.arange(L)/SR)*np.exp(-np.linspace(0, 8, L))
fx = np.zeros(n); sos = butter(2, [800, 6000], btype='band', fs=SR, output='sos')
for bt in [b['t'] for b in beats if b['t'] > 0] + [cta_at]:
    L = int(SR*0.45); s = int(bt*SR) - int(SR*0.2)
    if 0 <= s and s+L <= n:
        w = sosfilt(sos, rng.standard_normal(L)); fx[s:s+L] += 0.08*w/np.abs(w).max()*np.sin(np.linspace(0, np.pi, L))**2
out = v + bed + pulse + fx; out = out/np.abs(out).max()*0.95
sf.write(f'{work}/mix.wav', np.stack([out, out], 1), SR)
print(story['slug'], 'dur', round(dur, 1), 'beats', len(beats))
