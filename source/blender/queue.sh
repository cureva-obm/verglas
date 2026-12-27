#!/bin/bash
# Очередь рендера: берёт строки из renders/queue.txt сверху вниз, порядок можно менять на ходу. Два таких процесса делят ядра пополам.  queue.sh 1|2
cd "$(dirname "$0")/.."; export BLENDER=${BLENDER:-blender}; Q=renders/queue.txt; END=$((SECONDS+6900))
while [ $SECONDS -lt $END ]; do
  L=$(flock renders/queue.lock bash -c "head -n1 $Q; sed -i 1d $Q"); [ -z "$L" ] && break
  echo "== $L"; timeout $((END-SECONDS)) $BLENDER -b --python blender/${L} 2>&1 | grep --line-buffered -E "FRAME|Error|line [0-9]+, in"; [ ${PIPESTATUS[0]} = 124 ] && { flock renders/queue.lock sed -i "1i $L" $Q; break; }
done; echo "QUEUE $1 конец, осталось $(grep -c . $Q)"
