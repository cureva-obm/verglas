#!/bin/bash
# Чистовой рендер, порядок: сначала полный фильм через кадр (компьютер, телефон), затем остальные кадры.
# Чётные кадры 232-288 и нечётные 1-57 не нужны: там движение медленное, их точно досчитывает assemble.py.
# Готовые кадры пропускаются, скрипт можно прерывать и запускать снова.  render_all.sh A|B [секунд]
cd "$(dirname "$0")/.."; B=${BLENDER:-blender}; END=$((SECONDS+${2:-6600})); D="cam=d out=renders/final res=1600x900"; M="cam=m out=renders/final res=810x1440"
K=.035   # сразу после погружения выдержка короче: иначе пузырьки у поверхности смазываются в светлые прямоугольники
r(){ local l=$((END-SECONDS)); [ $l -gt 60 ] || exit 0; timeout $l $B -b --python blender/scene.py -- "$@" 2>&1 | grep --line-buffered -E "FRAME|Error|line [0-9]+, in"; }
back(){ seq -s, $1 -$3 $2; }   # список кадров с конца: два процесса идут навстречу друг другу
if [ "$1" = A ]; then
  r mode=above frames=0-102 step=2 spp=16 blur=.4 $D; r mode=above frames=104-154 step=2 spp=18 $D; r mode=above frames=149-153 step=2 spp=18 $D
  r mode=above frames=0-102 step=2 spp=14 blur=.4 $M; r mode=above frames=104-154 step=2 spp=16 $M; r mode=above frames=149-153 step=2 spp=16 $M
  r mode=under frames=$(back 309 179 2) spp=14 blur=.12 $M; r mode=under frames=$(back 177 163 2) spp=14 blur=$K $M
  r mode=above frames=105-147 step=2 spp=18 $D; r mode=above frames=59-103 step=2 spp=16 blur=.4 $D
  r mode=above frames=105-147 step=2 spp=16 $M; r mode=above frames=59-103 step=2 spp=14 blur=.4 $M
  r mode=under frames=$(back 308 290 2) spp=14 blur=.12 $M; r mode=under frames=$(back 230 180 2) spp=14 blur=.12 $M; r mode=under frames=$(back 178 162 2) spp=14 blur=$K $M
else
  r mode=under frames=147-161 step=2 spp=11 $D; r mode=under frames=148-154 step=2 spp=11 $D; r mode=under frames=163-167 step=2 spp=14 blur=$K $D; r mode=under frames=169-309 step=2 spp=14 blur=.3 $D
  r mode=under frames=147-161 step=2 spp=11 $M; r mode=under frames=148-154 step=2 spp=11 $M; r mode=under frames=163-177 step=2 spp=14 blur=$K $M; r mode=under frames=179-309 step=2 spp=14 blur=.12 $M
  r mode=under frames=156-160 step=2 spp=11 $D; r mode=under frames=162-168 step=2 spp=14 blur=$K $D; r mode=under frames=170-230 step=2 spp=14 blur=.3 $D; r mode=under frames=290-308 step=2 spp=14 blur=.3 $D
  r mode=under frames=156-160 step=2 spp=11 $M; r mode=under frames=162-178 step=2 spp=14 blur=$K $M; r mode=under frames=180-230 step=2 spp=14 blur=.12 $M; r mode=under frames=290-308 step=2 spp=14 blur=.12 $M
fi; echo ALLDONE $1
