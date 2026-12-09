"""Cel-shading STAR EXPOSE builder: story JSON -> narration + cfg.json + mix.wav
Usage: python3 cel/build_cel.py cel/stories/<file>.json
"""
import sys, os, json, re, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
from kokoro_onnx import Kokoro

HERE = os.path.dirname(os.path.abspath(__file__))
story = json.load(open(sys.argv[1]))
VOICE, SPEED, SR = story.get('voice', 'af_heart'), story.get('speed', 1.1), 24000
TTS = os.environ.get('TTS_DIR', os.path.expanduser('~/tts'))
# kokoro-v1.0-timed.onnx = the same model with its internal duration tensor exposed as an output
# (made by cel/make_timed_model.py), so captions use the real per-phoneme timing of the narration.
_model = f'{TTS}/kokoro-v1.0-timed.onnx' if os.path.exists(f'{TTS}/kokoro-v1.0-timed.onnx') else f'{TTS}/kokoro-v1.0.onnx'
k = Kokoro(_model, f'{TTS}/voices-v1.0.bin')
TIMED = getattr(k, 'has_timings', False)
print('word timing:', 'REAL (phoneme durations)' if TIMED else 'ESTIMATED (run cel/make_timed_model.py!)')

def word_times(text, spoken, d):
    """Start/end of every word in `text` (seconds, from the start of its audio)."""
    words = text.split()
    groups, cur = [], []
    for s in spoken:
        if s.phoneme == ' ':
            if cur: groups.append(cur); cur = []
        elif re.match(r"[\wɐ-ʯæðħŋøœθˈˌː]", s.phoneme):
            cur.append(s)
    if cur: groups.append(cur)
    spans = [(g[0].start, g[-1].end) for g in groups]
    if len(spans) == len(words): return spans
    if spans:  # the phonemizer merges function words ("on the" -> ɔnðə) or splits some: align with a DP
        PH = re.compile(r"[\wɐ-ʯæðħŋøœθː]")
        wl = [max(1, len(PH.findall(k.tokenizer.phonemize(x, 'en-us')))) for x in words]
        gl = [max(1, len([s for s in g if s.phoneme not in 'ˈˌ'])) for g in groups]
        import math
        W, G = len(words), len(groups); INF = 1e9
        best = [[INF]*(G+1) for _ in range(W+1)]; back = [[None]*(G+1) for _ in range(W+1)]; best[0][0] = 0
        for i in range(W+1):
            for j in range(G+1):
                if best[i][j] >= INF: continue
                for a, b in ((1, 1), (2, 1), (3, 1), (1, 2), (1, 3)):
                    if i+a <= W and j+b <= G:
                        c = best[i][j] + abs(math.log(sum(wl[i:i+a]) / sum(gl[j:j+b]))) + (0.15 if (a, b) != (1, 1) else 0)
                        if c < best[i+a][j+b]: best[i+a][j+b] = c; back[i+a][j+b] = (a, b)
        if best[W][G] < INF:
            out, i, j, segs = [None]*W, W, G, []
            while i or j:
                a, b = back[i][j]; segs.append((i-a, a, j-b, b)); i -= a; j -= b
            for i0, a, j0, b in segs:
                s0, s1 = spans[j0][0], spans[j0+b-1][1]; tot = sum(wl[i0:i0+a]); acc = 0
                for q in range(a):
                    out[i0+q] = (s0 + (s1-s0)*acc/tot, s0 + (s1-s0)*(acc+wl[i0+q])/tot); acc += wl[i0+q]
            print('  aligned %d words to %d phoneme groups (DP): %s' % (W, G, text[:50]))
            return out
        a0, a1 = spans[0][0], spans[-1][1]
        a0, a1 = spans[0][0], spans[-1][1]
    else:
        a0, a1 = 0.0, d
    w = [max(1, len(re.sub(r'[^A-Za-z0-9]', '', x))) + 1 for x in words]; tot = sum(w); acc = 0; out = []
    for x in w:
        out.append((a0 + (a1-a0)*acc/tot, a0 + (a1-a0)*(acc+x)/tot)); acc += x
    print('  ! word/phoneme group mismatch (%d vs %d) -> proportional fallback: %s' % (len(words), len(spans), text[:50]))
    return out
work = os.path.join(HERE, 'work', story['slug']); os.makedirs(work, exist_ok=True)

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

LEAD = 0.6
ONSET = 0.035  # consonant onsets start ~35 ms before the duration-predictor boundary (measured)
audio, beats, caps = [np.zeros(int(SR*LEAD), np.float32)], [], []
t = LEAD
for i, sc in enumerate(story['scenes']):
    if TIMED:
        a, _, spoken = k.create_timed(sc['say'], voice=VOICE, speed=SPEED, lang='en-us')
        a = a.astype(np.float32); d = len(a)/SR; wt = word_times(sc['say'], spoken, d)
    else:
        a, _ = k.create(sc['say'], voice=VOICE, speed=SPEED, lang='en-us'); a = trim(a.astype(np.float32)); d = len(a)/SR
        wt = word_times(sc['say'], [], d)
    gap = 0.38
    first = t + wt[0][0]
    beats.append(dict(t=round(0 if i == 0 else first-0.25, 3), scene={k2: v for k2, v in sc.items() if k2 != 'say'}))
    hl = set(re.sub(r"[^A-Za-z0-9']", '', w).upper() for w in sc.get('hl', []))
    cs = chunks(sc['say']); wi = 0
    for c in cs:
        ws = []
        for w in c.split():
            b = re.sub(r"[^A-Za-z0-9']", '', w).upper()
            ws.append({'w': w.upper(), 'g': bool(b and (b in hl or b.isdigit())), 'ts': round(max(0, t + wt[wi][0] - ONSET), 3), 'te': round(t + wt[wi][1], 3)}); wi += 1
        caps.append(dict(t0=ws[0]['ts'], t1=ws[-1]['te'], ws=ws))
    audio += [a, np.zeros(int(SR*gap), np.float32)]; t += d + gap
tail = max(story.get('tail', 1.6), story.get('minDur', 61.0) - t); dur = t + tail; audio.append(np.zeros(int(SR*tail), np.float32))
v = np.concatenate(audio); v = v/max(1e-6, np.abs(v).max())*0.9
for i, b in enumerate(beats):
    b['d'] = round((beats[i+1]['t'] if i+1 < len(beats) else dur) - b['t'], 3)
json.dump(dict(out=story['slug'], ticker=story.get('ticker','CELEB NEWS'), theme=story.get('theme','none'), cover=story.get('cover'), notes=story.get('notes', []), dur=round(dur, 2), beats=beats, caps=caps), open(f'{work}/cfg.json', 'w'))


sf.write(f'{work}/voice.wav', v, SR)

if story.get('style') == 'lux':
    n = len(v); rng = np.random.default_rng(11); music = np.zeros(n); fxs = np.zeros(n)
    def env(L, a=0.005, d=6.0):
        e = np.exp(-np.linspace(0, d, L)); k = max(1, int(a*SR)); e[:k] *= np.linspace(0, 1, k); return e
    def put(buf, sig, at, g):
        s = int(at*SR); L = min(len(sig), n-s)
        if s >= 0 and L > 0: buf[s:s+L] += g*sig[:L]
    def tone(f, L, harm=(1, .35, .12)):
        x = np.arange(L)/SR; return sum(h*np.sin(2*np.pi*f*(k+1)*x) for k, h in enumerate(harm))
    bpm = 88; spb = 60/bpm
    chords = [(110.0, [220.0, 261.63, 329.63]), (87.31, [174.61, 220.0, 261.63]), (130.81, [196.0, 261.63, 329.63]), (98.0, [196.0, 246.94, 293.66])]  # Am F C G
    bars = int(n/SR/(spb*4)) + 2
    hp = butter(2, 8000, btype='high', fs=SR, output='sos'); lp = butter(2, 1800, btype='low', fs=SR, output='sos')
    for bi in range(bars):
        root, ch = chords[bi % 4]; t0 = bi*spb*4
        L = int(SR*spb*4); x = np.arange(L)/SR
        put(music, np.sin(2*np.pi*root/2*x)*np.sin(np.linspace(0, np.pi, L))**.6, t0, 0.05)                      # sub pad
        pad = sum(np.sin(2*np.pi*f*x + 0.3*np.sin(2*np.pi*0.2*x)) for f in ch)/3
        put(music, sosfilt(lp, pad)*np.sin(np.linspace(0, np.pi, L)), t0, 0.035)                                  # warm pad
        for q in range(4):
            tb = t0 + q*spb
            if q in (0, 2):
                Lk = int(SR*0.35); f = 42+55*np.exp(-np.linspace(0, 14, Lk)); put(music, np.sin(2*np.pi*np.cumsum(f)/SR)*env(Lk, d=7), tb, 0.11)
            if q in (1, 3):
                Ls = int(SR*0.2); put(music, sosfilt(butter(2, [900, 6000], btype='band', fs=SR, output='sos'), rng.standard_normal(Ls))*env(Ls, d=12), tb, 0.025)
            for h in range(2):
                Lh = int(SR*0.05); put(music, sosfilt(hp, rng.standard_normal(Lh))*env(Lh, d=8), tb+h*spb/2+spb/4, 0.012)
            # plucked arpeggio (piano-ish)
            f = ch[(bi+q) % 3]*2; Lp = int(SR*0.9); put(music, tone(f, Lp)*env(Lp, d=5), tb, 0.022)
    for b in beats[1:]:
        L = int(SR*0.45); w = sosfilt(butter(2, [300, 7000], btype='band', fs=SR, output='sos'), rng.standard_normal(L))
        put(fxs, w/np.abs(w).max()*np.linspace(0, 1, L)**2, b['t']-0.45, 0.07)                                    # curtain swell
        Lb = int(SR*1.0); f = 50+30*np.exp(-np.linspace(0, 8, Lb)); put(fxs, np.sin(2*np.pi*np.cumsum(f)/SR)*env(Lb, d=4), b['t'], 0.16)  # boom
        Lg = int(SR*1.2); put(fxs, sum(np.sin(2*np.pi*fq*np.arange(Lg)/SR) for fq in (1760, 2217.5, 2637))/3*env(Lg, a=0.01, d=4), b['t']+0.05, 0.03)  # shimmer
    Lg = int(SR*1.6); put(fxs, sum(np.sin(2*np.pi*fq*np.arange(Lg)/SR) for fq in (880, 1318.5, 1760, 2637))/4*env(Lg, a=0.02, d=3), 0.05, 0.05)
    for c in caps:
        nw = len(c['ws'])
        for j, w in enumerate(c['ws']):
            if not w['g']: continue
            tw = w.get('ts', c['t0'] + (c['t1']-c['t0'])*j/nw) - 0.03; Lh = int(SR*0.25)
            f = 70+90*np.exp(-np.linspace(0, 20, Lh)); put(fxs, np.sin(2*np.pi*np.cumsum(f)/SR)*env(Lh, d=9), tw, 0.10)
            Lt = int(SR*0.06); put(fxs, sosfilt(hp, rng.standard_normal(Lt))*env(Lt, d=7), tw, 0.035)
    # outro sting: paparazzi burst — a camera shutter click for every flash (times match STING_FLASHES in keynote_src.html)
    for i, fp in enumerate([.36, .43, .48, .55, .60, .66, .72, .79]):
        ts = dur - 2.1 + fp*2.1; L1 = int(SR*0.012); L2 = int(SR*0.03)
        put(fxs, sosfilt(hp, rng.standard_normal(L1))*env(L1, d=4), ts, 0.16 + 0.04*(i % 3))
        put(fxs, sosfilt(hp, rng.standard_normal(L2))*env(L2, d=8), ts + 0.045, 0.10)
        Lw = int(SR*0.09); put(fxs, np.sin(2*np.pi*(2400+800*np.linspace(0, 1, Lw))*np.arange(Lw)/SR)*env(Lw, d=10), ts, 0.015)
    venv = np.convolve(np.abs(v), np.ones(int(SR*0.15))/int(SR*0.15), mode='same'); duck = 1-0.5*np.clip(venv/0.05, 0, 1)
    out = v + music*duck + fxs; out = out/np.abs(out).max()*0.95
    sf.write(f'{work}/mix.wav', np.stack([out, out], 1), SR)
    print(story['slug'], 'dur', round(dur, 1), 'scenes', len(beats), '(lux)'); sys.exit(0)

if story.get('style') == 'news':
    n = len(v); tt = np.arange(n)/SR; rng = np.random.default_rng(3)
    spb = 0.5; music = np.zeros(n)
    def env(L, a=0.004, d=8.0): e = np.exp(-np.linspace(0, d, L)); k = max(1, int(a*SR)); e[:k] *= np.linspace(0, 1, k); return e
    def add(sig, at, g):
        s = int(at*SR); L = min(len(sig), n-s)
        if s >= 0 and L > 0: music[s:s+L] += g*sig[:L]
    def saw(f, L):
        ph = np.arange(L)*f/SR; return 2*(ph % 1)-1
    lp = butter(2, 2600, btype='low', fs=SR, output='sos'); bp = butter(2, [180, 5000], btype='band', fs=SR, output='sos')
    prog = [(55.0, 220.0), (55.0, 220.0), (43.65, 174.6), (49.0, 196.0)]  # A, A, F, G (roots, string base)
    bars = int(n/SR/(spb*4)) + 2
    for bi in range(bars):
        root, sb = prog[bi % 4]; t0 = bi*spb*4
        for q in range(4):
            tb = t0 + q*spb
            # kick on 1 & 3, snare on 2 & 4
            L = int(SR*0.25)
            if q % 2 == 0:
                f = 45+70*np.exp(-np.linspace(0, 18, L)); add(np.sin(2*np.pi*np.cumsum(f)/SR)*env(L, d=9), tb, 0.16)
            else:
                Ls = int(SR*0.16); add(sosfilt(bp, rng.standard_normal(Ls))*env(Ls, d=10), tb, 0.06)
            # pizz bass on the beat
            Lb = int(SR*0.3); add(np.sin(2*np.pi*root*np.arange(Lb)/SR)*env(Lb, d=7), tb, 0.13)
            # string ostinato in eighths: root-fifth-octave-fifth
            for e8, mul in enumerate([1, 1.5, 2, 1.5]):
                if e8 % 2 == q % 2 or True:
                    pass
            for h in range(2):
                mul = [1, 1.5, 2, 1.5][(q*2+h) % 4]; Le = int(SR*0.22)
                sig = sosfilt(lp, saw(sb*mul, Le)) * env(Le, a=0.01, d=5)
                add(sig, tb + h*spb/2, 0.035)
            # hats on off-beats
            Lh = int(SR*0.04); add(sosfilt(butter(2, 7500, btype='high', fs=SR, output='sos'), rng.standard_normal(Lh))*env(Lh, d=6), tb+spb/2, 0.02)
        # horn pad
        Lp = int(SR*spb*4); pad = (np.sin(2*np.pi*sb/2*np.arange(Lp)/SR) + 0.5*np.sin(2*np.pi*sb*0.75*np.arange(Lp)/SR)) * np.sin(np.linspace(0, np.pi, Lp))
        add(pad, t0, 0.025)
    fxs = np.zeros(n)
    def addfx(sig, at, g):
        s = int(at*SR); L = min(len(sig), n-s)
        if s >= 0 and L > 0: fxs[s:s+L] += g*sig[:L]
    for b in beats[1:]:
        L = int(SR*0.7); f = 62+40*np.exp(-np.linspace(0, 10, L)); addfx(np.sin(2*np.pi*np.cumsum(f)/SR)*env(L, d=5), b['t'], 0.22)   # timpani
        Lw = int(SR*0.45); w = sosfilt(bp, rng.standard_normal(Lw)); addfx(w/np.abs(w).max()*np.sin(np.linspace(0, np.pi, Lw))**2, b['t']-0.3, 0.06)  # whoosh
        Lg = int(SR*0.6); addfx((np.sin(2*np.pi*1760*np.arange(Lg)/SR)+0.4*np.sin(2*np.pi*3520*np.arange(Lg)/SR))*env(Lg, d=7), b['t']+0.05, 0.035)  # glock
    # sting hit
    L = int(SR*1.2); addfx((np.sin(2*np.pi*55*np.arange(L)/SR)+0.6*sosfilt(lp, saw(110, L)))*env(L, d=4), 0.16, 0.25)
    Lg = int(SR*0.8)
    for k, fr in enumerate([1318.5, 1760, 2637]): addfx(np.sin(2*np.pi*fr*np.arange(Lg)/SR)*env(Lg, d=6), 0.5+k*0.1, 0.04)
    # duck music under voice
    venv = np.abs(v); win = int(SR*0.15); venv = np.convolve(venv, np.ones(win)/win, mode='same'); duck = 1 - 0.55*np.clip(venv/0.05, 0, 1)
    out = v + music*duck + fxs; out = out/np.abs(out).max()*0.95
    sf.write(f'{work}/mix.wav', np.stack([out, out], 1), SR)
    print(story['slug'], 'dur', round(dur, 1), 'scenes', len(beats), '(news)'); sys.exit(0)

# music bed: dark pulse + sub + hats, whoosh + impact on each scene change, shutter clicks
n = len(v); tt = np.arange(n)/SR; rng = np.random.default_rng(7)
bpm = 96; spb = 60/bpm
bed = 0.03*np.sin(2*np.pi*49*tt)*(0.55+0.45*np.sin(2*np.pi*tt/(spb*8))) + 0.018*np.sin(2*np.pi*73.4*tt)
kick = np.zeros(n); hat = np.zeros(n)
hp = butter(2, 7000, btype='high', fs=SR, output='sos')
for bt in np.arange(0, n/SR, spb):
    s = int(bt*SR); L = min(int(SR*0.22), n-s)
    if L > 0:
        env = np.exp(-np.linspace(0, 9, L)); f = 42+60*np.exp(-np.linspace(0, 20, L))
        kick[s:s+L] += 0.13*np.sin(2*np.pi*np.cumsum(f)/SR)*env
    s2 = int((bt+spb/2)*SR); L2 = min(int(SR*0.05), n-s2)
    if L2 > 0: hat[s2:s2+L2] += 0.025*sosfilt(hp, rng.standard_normal(L2))*np.exp(-np.linspace(0, 6, L2))
fx = np.zeros(n); bp = butter(2, [600, 7000], btype='band', fs=SR, output='sos')
for b in beats[1:]:
    L = int(SR*0.5); s = int(b['t']*SR) - int(SR*0.3)
    if 0 <= s and s+L <= n:
        w = sosfilt(bp, rng.standard_normal(L)); fx[s:s+L] += 0.09*w/np.abs(w).max()*np.sin(np.linspace(0, np.pi, L))**2
    s = int(b['t']*SR) + int(SR*0.12); L = min(int(SR*0.5), n-s)
    if L > 0: fx[s:s+L] += 0.12*np.sin(2*np.pi*38*np.arange(L)/SR)*np.exp(-np.linspace(0, 7, L))
for ft in [0.15, 0.55, 0.9] + [b['t']+0.15 for b in beats if b['scene'].get('flash')]:
    s = int(ft*SR); L = min(int(SR*0.06), n-s)
    if L > 0: fx[s:s+L] += 0.07*sosfilt(hp, rng.standard_normal(L))*np.exp(-np.linspace(0, 5, L))
out = v + bed + kick + hat + fx; out = out/np.abs(out).max()*0.95
sf.write(f'{work}/mix.wav', np.stack([out, out], 1), SR)
print(story['slug'], 'dur', round(dur, 1), 'scenes', len(beats))
