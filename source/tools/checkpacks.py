"""Сверка: каждый пакет кадров на диске совпадает со списком в film.json."""
import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import json,os; os.chdir((_R+'/site')); F=json.load(open('js/film.json')); bad=0
for c in 'dm':
    for i,p in enumerate(F[c]['packs']): bad+=sum(p['s'])+sum(p.get('m',[]))!=os.path.getsize(f'frames/{c}/'+F[c].get('tag','p')+f'{i:02d}.webp')
    for i,p in enumerate(F[c].get('idle',{}).get('packs',[])): bad+=sum(p['s'])!=os.path.getsize(f'frames/{c}/i{i:02d}.webp')
    n=len([f for f in os.listdir(f'frames/{c}') if f.startswith(F[c].get('tag','p'))]); bad+=n!=len(F[c]['packs']); print(c,'пакетов',n,'pace',len(F['pace']))
print('ОШИБКИ',bad) if bad else print('пакеты совпадают')
