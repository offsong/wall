#!/bin/bash
#./play.sh
python3 dup_check.py
python3 check.py
python3 truefalse.py
python3 category_474.py
read -r -p "icon 순서를 섞을까요? [y/N] " ans
if [[ "$ans" == [yY] ]]; then python3 shuffle_icon.py; else echo "icon 섞기 건너뜀"; fi
