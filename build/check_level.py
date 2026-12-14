"""Báo từ vượt mức / ngoài đại cương trong bài đọc.

Chạy: python -I build/check_level.py data/bai-doc/hsk3.txt 3
"""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from textlib import HAN, load_lexicon, load_vocab, parse_readings, segment, word_levels

sys.stdout.reconfigure(encoding="utf-8")
path, level = sys.argv[1], int(sys.argv[2])
lv = word_levels(load_vocab())
lex = load_lexicon() | set(lv)
total_over = Counter()
for i, it in enumerate(parse_readings(path), 1):
    toks = [t for t in segment("".join(it["zh"]), lex) if HAN.match(t)]
    over = [t for t in toks if lv.get(t, 9) > level]
    # từ ngoài đại cương nhưng mọi chữ của nó có trong từ đã học -> coi là nhẹ
    hard = [t for t in over if lv.get(t, 9) <= 6 or not all(lv.get(c, 9) <= level for c in t)]
    total_over.update(hard)
    nchar = sum(len(p) for p in it["zh"])
    print(f"{i:2} {it['t']} ({nchar} chữ, {len(hard)}/{len(toks)} vượt):",
          " ".join(f"{t}{lv.get(t, '·')}" for t in dict.fromkeys(hard)))
print("TOP:", total_over.most_common(40))
