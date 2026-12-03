#!/bin/zsh
# 把 bodies/*.body 串成自足的 .cir：模型 + 本體，並把 .include circuit.inc.txt 原地展開
# （LTspice 線上版只開單一檔案）。.cir 是產物，但照樣進版控。
set -e
cd "$(dirname "$0")"
for b in bodies/*.body; do
  n=$(basename "$b" .body)
  { head -1 "$b"; cat model-2n2222.txt; tail -n +2 "$b" | sed -e '/^\.include circuit\.inc\.txt$/{r circuit.inc.txt' -e 'd' -e '}'; } > "$n.cir"
  echo "寫出 $n.cir"
done
