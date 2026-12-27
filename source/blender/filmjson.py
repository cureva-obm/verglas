"""Запись site/js/film.json под блокировкой: сборщики для компьютера и телефона могут работать одновременно и не затирают друг друга."""
import os as _os; _R=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import fcntl,json,os
P=(_R+'/site/js/film.json')
def patch(fn):
    with open((_R+'/renders/film.lock'),'w') as L:
        fcntl.flock(L,fcntl.LOCK_EX); J=json.load(open(P)); fn(J); json.dump(J,open(P+'.new','w'),separators=(',',':')); os.replace(P+'.new',P); return J
