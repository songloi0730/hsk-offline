"""Chọn 1 câu ví dụ cho mỗi từ vựng từ kho câu Tatoeba (CC BY 2.0 FR).

Chạy (sau build_vocab.py):  python -I build/build_examples.py
Vào:  _src/tatoeba/{cmn,eng,vie}_sentences.tsv.bz2, cmn-eng_links.tsv.bz2, cmn-vie_links.tsv.bz2
Ra:   data/_gen/examples.json  {chỉ số từ: ["từ|tách|bằng|gạch", "pīnyīn|…", "câu tiếng Anh", "câu tiếng Việt"]}

Tiêu chí chọn câu: chứa đúng từ đó như một từ khi tách câu (không khớp nhầm 会 trong 会议), viết bằng chữ giản thể,
dài 5–22 chữ, có bản dịch, các từ còn lại càng dễ (cấp HSK thấp) càng tốt.
"""
import bz2
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import POLY, load_cv, num_to_mark  # noqa: E402
from textlib import DICT_SRC, HAN, HERE, load_lexicon, load_vocab, segment, word_levels  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
T = HERE / "_src" / "tatoeba"


def read_tsv(name):
    with bz2.open(T / name, "rt", encoding="utf-8") as f:
        for line in f:
            yield line.rstrip("\n").split("\t")


def main():
    vocab = load_vocab()
    lv = word_levels(vocab)
    lex = load_lexicon() | set(lv)
    cv = load_cv()

    # chữ chỉ có ở dạng phồn thể (xuất hiện ở cột phồn thể CEDICT nhưng không bao giờ ở cột giản thể)
    trad, simp = set(), set()
    with open(DICT_SRC / "cedict_ts.u8", encoding="utf-8") as f:
        for line in f:
            if not line.startswith("#"):
                p = line.split(" ", 2)
                if len(p) > 2:
                    trad.update(p[0])
                    simp.update(p[1])
    trad_only = trad - simp

    zh = {}
    for sid, _, text in read_tsv("cmn_sentences.tsv.bz2"):
        text = text.strip()
        n = len(HAN.findall(text))
        if 5 <= n <= 22 and not (set(text) & trad_only) and not re.search(r"[A-Za-z0-9]", text):
            zh[sid] = text
    links = {"eng": defaultdict(list), "vie": defaultdict(list)}
    for lang in ("eng", "vie"):
        for a, b in read_tsv(f"cmn-{lang}_links.tsv.bz2"):
            if a in zh:
                links[lang][a].append(b)
    need = {lang: {b for v in links[lang].values() for b in v} for lang in links}
    trans = {"eng": {}, "vie": {}}
    for lang in ("eng", "vie"):
        for sid, _, text in read_tsv(f"{lang}_sentences.tsv.bz2"):
            if sid in need[lang]:
                trans[lang][sid] = text
    print(f"câu tiếng Trung hợp lệ {len(zh)}, có bản dịch Anh {len(links['eng'])}, Việt {len(links['vie'])}")

    # tách từ từng câu, lập chỉ mục từ -> các câu
    index, segs = defaultdict(list), {}
    for sid, text in zh.items():
        if sid not in links["eng"] and sid not in links["vie"]:
            continue
        toks = segment(text, lex)
        segs[sid] = toks
        for t in set(toks):
            if HAN.match(t):
                index[t].append(sid)

    def pinyin(t):
        v = next((x for x in vocab if False), None)  # noqa: F841 (giữ cấu trúc đơn giản)
        if not HAN.match(t):
            return t
        if t in POLY:
            return POLY[t]
        if t in vmap:
            return vmap[t]["p"].split("/")[0]
        if t in cv:
            return num_to_mark(cv[t][0])
        return "".join(POLY.get(c) or (vmap[c]["p"].split("/")[0] if c in vmap else num_to_mark(cv[c][0]) if c in cv else "")
                       for c in t)

    vmap = {}
    for v in vocab:
        if v["w"] not in vmap or (v["l"] or 9) < (vmap[v["w"]]["l"] or 9):
            vmap[v["w"]] = v

    out, used = {}, defaultdict(int)
    for i, v in enumerate(vocab):
        own = min(x for x in (v["l"] or 9, v["l21"] or 9))
        best, best_score = None, None
        for sid in index.get(v["w"], []):
            toks = segs[sid]
            others = [lv.get(t, 9) for t in toks if HAN.match(t) and t != v["w"]]
            hard = sum(1 for x in others if x > max(own, 2) + 1)
            n = len(HAN.findall(zh[sid]))
            # câu liệt kê (nhiều dấu 、) hoặc có 2 token 1 chữ giống nhau liền nhau (thường là lỗi gõ, vd 马|马)
            odd = zh[sid].count("、") + sum(1 for a, b in zip(toks, toks[1:]) if a == b and len(a) == 1 and HAN.match(a))
            score = (hard * 10 + odd * 8 + abs(n - 11) + (0 if sid in links["vie"] else 2) + used[sid] * 3)
            if best_score is None or score < best_score:
                best, best_score = sid, score
        if best is None:
            continue
        used[best] += 1
        toks = segs[best]
        en = next((trans["eng"][b] for b in links["eng"].get(best, []) if b in trans["eng"]), "")
        vi = next((trans["vie"][b] for b in links["vie"].get(best, []) if b in trans["vie"]), "")
        out[i] = ["|".join(toks), "|".join(pinyin(t) for t in toks), en, vi]

    (HERE / "data" / "_gen" / "examples.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    # cặp câu Trung–Việt cho phần luyện dịch (mọi câu hợp lệ có bản dịch tiếng Việt)
    vie_pairs = [[zh[a], trans["vie"][b]] for a, bs in links["vie"].items() for b in bs[:1] if b in trans["vie"]]
    (HERE / "data" / "_gen" / "tatoeba_vie.json").write_text(json.dumps(vie_pairs, ensure_ascii=False), encoding="utf-8")
    print("cặp Trung–Việt cho luyện dịch:", len(vie_pairs))
    for k in range(1, 8):
        tot = [i for i, v in enumerate(vocab) if v["l"] == k]
        print(f"HSK{k if k < 7 else '7-9'} (2025): {sum(1 for i in tot if i in out)}/{len(tot)} từ có câu ví dụ")
    print("có tiếng Việt:", sum(1 for x in out.values() if x[3]), "| tổng", len(out))
    for i in [1, 2, 50, 400, 1500, 3000, 4500]:
        if i in out:
            print(vocab[i]["w"], out[i])


if __name__ == "__main__":
    main()
