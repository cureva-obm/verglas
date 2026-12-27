#!/bin/bash
# cache/watch_ao.glb -> site/models/watch.glb и watch.json. --flatten false обязателен: иначе стрелки, турбийон, баланс и ротор теряют оси и стоят.
set -e; cd "$(dirname "$0")/.."; tools/node_modules/.bin/gltf-transform optimize cache/watch_ao.glb site/models/watch.glb --compress meshopt --texture-compress webp --texture-size 2048 --simplify false --palette false --join false --flatten false | tail -1
python3 -I - <<'P'
import json,struct,base64
b=open('site/models/watch.glb','rb').read(); n=struct.unpack('<I',b[12:16])[0]; N={q.get('name') for q in json.loads(b[20:20+n])['nodes']}; miss={'HandH','HandM','HandS','Tourbillon','Balance','BalanceBack','Rotor'}-N
assert not miss,f'нет подвижных узлов: {miss}'; json.dump({'glb':base64.b64encode(b).decode()},open('site/models/watch.json','w')); print('модель',len(b)//1024,'КБ, подвижные узлы на месте')
P
