#!/usr/bin/env bash
set -e
python donnees.py
for p in '100 4' '200 8' '300 12' '500 16' '600 24'; do
    python src/train.py $p
done
echo 'TP1 termine - consultez http://127.0.0.1:5000'
