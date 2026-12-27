#!/bin/bash
# Парение у первого экрана: чистый фон без часов + 64 позы часов (рендерится только область вокруг них).  render_idle.sh d|m 0|1
cd "$(dirname "$0")/.."; B=${BLENDER:-blender}; c=$1; [ $c = d ] && R="res=1600x900 spp=16 crop=.500,.835,.165,.950" || R="res=810x1440 spp=16 crop=$3"
r(){ $B -b --python blender/scene.py -- mode=above idle=1 cam=$c out=renders/idle $R "$@" 2>&1 | grep --line-buffered -E "FRAME|Error|line [0-9]+, in"; }
[ $2 = 0 ] && { L=$(seq -s, 0 2 63); r frames=$L; } || { L=$(seq -s, 1 2 63); r frames=$L; }
[ $2 = 0 ] && $B -b --python blender/scene.py -- mode=above idle=1 plate=1 cam=$c out=renders/idle ${R%crop*} frames=0 2>&1 | grep -E "FRAME|Error|line [0-9]+, in"; echo IDLEDONE $c $2
