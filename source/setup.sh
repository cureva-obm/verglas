#!/bin/bash
# Подготовка исходников к работе: связывает их с сайтом из этого же репозитория и распаковывает воду и кадры фильма.
# Нужны Python 3 с numpy и opencv-python-headless. Запуск: bash source/setup.sh
set -e; cd "$(dirname "$0")"; [ -e site ] || ln -s .. site; python3 blender/archive.py unpack data; echo "Готово: site, cache/water и renders/master на месте"
