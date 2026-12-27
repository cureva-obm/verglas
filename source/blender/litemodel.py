"""Лёгкая копия 3D-модели для Android: те же детали, но картинки 1024 вместо 2048. Уменьшать их на телефоне дорого: страница замирает на 0,2 с.
Запуск: python blender/litemodel.py  (после того как изменится models/watch.json или img/dial-*.webp)"""
import base64, copy, glob, json, os, struct
import cv2, numpy as np
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'site')
def half(raw, normal, q):
    im = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR); im = cv2.resize(im.astype(np.float32), (1024, 1024), interpolation=cv2.INTER_AREA)
    if normal: v = im / 127.5 - 1; v /= np.maximum(np.linalg.norm(v, axis=2, keepdims=True), 1e-6); im = (v + 1) * 127.5
    return cv2.imencode('.webp', np.clip(im + .5, 0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, q])[1].tobytes()
g = base64.b64decode(json.load(open(f'{R}/models/watch.json'))['glb']); n = struct.unpack('<I', g[12:16])[0]; J = json.loads(g[20:20 + n]); B = g[28 + n:]; swap = {}
for m in J['images']:
    v = J['bufferViews'][m['bufferView']]; o = v.get('byteOffset', 0); swap[m['bufferView']] = half(B[o:o + v['byteLength']], 'normal' in m['name'], 93 if 'normal' in m['name'] else 92)
out = bytearray()
for i, v in enumerate(J['bufferViews']):                       # заново складываем все куски подряд, с выравниванием
    e = v.get('extensions', {}).get('EXT_meshopt_compression'); s = e or v
    if s['buffer'] != 0: continue
    o = s.get('byteOffset', 0); d = swap.get(i) or B[o:o + s['byteLength']]
    while len(out) % 16: out.append(0)
    s['byteOffset'] = len(out); s['byteLength'] = len(d); out += d
while len(out) % 4: out.append(0)
J['buffers'][0]['byteLength'] = len(out); h = json.dumps(J, separators=(',', ':')).encode(); h += b' ' * (-len(h) % 4)
G = struct.pack('<III', 0x46546C67, 2, 28 + len(h) + len(out)) + struct.pack('<II', len(h), 0x4E4F534A) + h + struct.pack('<II', len(out), 0x004E4942) + bytes(out)
json.dump({'glb': base64.b64encode(G).decode()}, open(f'{R}/models/watch-s.json', 'w')); print('модель', len(g), '->', len(G))
for f in sorted(glob.glob(f'{R}/img/dial-*.webp')):
    if f.endswith('-s.webp') or f.endswith('-ao.webp'): continue
    d = half(open(f, 'rb').read(), False, 92); open(f[:-5] + '-s.webp', 'wb').write(d); print(os.path.basename(f), os.path.getsize(f), '->', len(d))
