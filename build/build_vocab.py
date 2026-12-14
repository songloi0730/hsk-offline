"""Ghép từ vựng HSK 1-6 (đại cương 11/2025) với nghĩa Việt/Anh, âm Hán Việt, bộ thủ.

Chạy:  python -I build/build_vocab.py
Ra:    data/_gen/vocab.json, data/_gen/chars.json, data/_gen/dict.json (từ điển phụ cho bài đọc)
"""
import csv
import glob
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent.parent
SRC = HERE / "_src"
DICT_SRC = HERE.parent / "tu-dien-offline" / "_src"  # dự án tu-dien-offline đặt cạnh dự án này
OUT = HERE / "data" / "_gen"
OUT.mkdir(parents=True, exist_ok=True)

SYL = Path(glob.glob(str(SRC / "hsk" / "hsk-*"))[0])
LEVELS = {"一级": 1, "二级": 2, "三级": 3, "四级": 4, "五级": 5, "六级": 6}
TONE_MARKS = {"\u0304": 1, "\u0301": 2, "\u030c": 3, "\u0300": 4}


def key_marked(p):
    """'xuéxí' -> ('xuexi', '22'); bỏ dấu cách, dấu nối, viết thường; ü -> v."""
    p = p.lower().replace("ü", "v").replace("u:", "v")
    letters, tones = [], []
    for ch in unicodedata.normalize("NFD", p):
        if ch in TONE_MARKS:
            tones.append(str(TONE_MARKS[ch]))
        elif ch == "\u0308":
            letters[-1] = "v"
        elif ch.isalpha():
            letters.append(ch)
    return "".join(letters), "".join(tones)


def key_num(p):
    """'xue2 xi2' -> ('xuexi', '22'); thanh nhẹ 5 bị bỏ."""
    p = p.lower().replace("u:", "v")
    return re.sub(r"[^a-z]", "", p), "".join(t for t in re.findall(r"[1-5]", p) if t != "5")


def load_cedict(path):
    d = defaultdict(list)
    rx = re.compile(r"^(\S+) (\S+) \[([^\]]*)\] /(.*)/\s*$")
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("#"):
                continue
            m = rx.match(line)
            if m:
                trad, simp, pin, defs = m.groups()
                d[simp].append((pin, [s for s in defs.split("/") if s], trad))
    return d


BAD_VI = re.compile(r"^(họ |biến thể|dạng (cổ|cũ|phồn)|xem |viết tắt của|cũng viết|tên riêng|như )", re.I)
BAD_EN = re.compile(r"^(surname |variant of|old variant|see |also written|abbr\. for|used in |CL:)", re.I)


def pick(entries, pin_key, bad, limit, maxlen):
    if not entries:
        return ""
    exact = [e for e in entries if key_num(e[0]) == pin_key]
    loose = [e for e in entries if key_num(e[0])[0] == pin_key[0]]
    cand = exact or loose or entries
    # đẩy mục tên riêng (pinyin viết hoa) xuống cuối
    cand = sorted(cand, key=lambda e: e[0][:1].isupper())
    senses = []
    for _, defs, *_ in cand:
        for s in defs:
            s = s.strip()
            if bad.match(s) or s in senses:
                continue
            senses.append(s)
    if not senses:
        senses = [s for _, defs, *_ in cand for s in defs][:1]
    out = ""
    for s in senses[:limit]:
        nxt = (out + "; " + s) if out else s
        if len(nxt) > maxlen and out:
            break
        out = nxt
    return out


def main():
    cv = load_cedict(DICT_SRC / "CVDICT.u8")
    ce = load_cedict(DICT_SRC / "cedict_ts.u8")

    # Hán Việt theo (chữ, pinyin có số)
    hv = defaultdict(list)
    with open(DICT_SRC / "hanviet-pinyin-wordlist-main" / "hanviet.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            for r in re.findall(r"'([^']+)'", row["hanviet"]):
                hv[row["char"]].append((row["pinyin"], r))

    # Unihan: bộ thủ + số nét + âm Việt dự phòng
    rad, strokes, kviet, kmand = {}, {}, {}, {}
    for fn in ("Unihan_IRGSources.txt", "Unihan_Readings.txt"):
        with open(SRC / "unihan" / fn, encoding="utf-8") as f:
            for line in f:
                if line.startswith("#") or not line.strip():
                    continue
                cp, field, val = line.rstrip("\n").split("\t", 2)
                ch = chr(int(cp[2:], 16))
                if field == "kRSUnicode":
                    rad[ch] = int(re.match(r"(\d+)", val).group(1))
                elif field == "kTotalStrokes":
                    strokes[ch] = int(val.split()[0])
                elif field == "kVietnamese":
                    kviet[ch] = val.split()[0]
                elif field == "kMandarin":
                    kmand[ch] = val.split()[0]

    # chữ giản -> phồn (Unihan) dùng khi từ không có trong CEDICT
    trad_of = {}
    with open(SRC / "unihan" / "Unihan_Variants.txt", encoding="utf-8") as f:
        for line in f:
            if "\tkTraditionalVariant\t" in line:
                cp, _, val = line.rstrip("\n").split("\t")
                ch = chr(int(cp[2:], 16))
                alts = [chr(int(v[2:], 16)) for v in val.split()]
                trad_of[ch] = next((a for a in alts if a != ch), ch)

    def hv_char(ch, p):
        opts = hv.get(ch) or hv.get(trad_of.get(ch, ch), [])
        if p:
            p = p.lower().replace("u:", "v")
            got = next((r for pp, r in opts if pp.lower() == p), None) \
                or next((r for pp, r in opts if pp != "*" and re.sub(r"\d", "", pp) == re.sub(r"\d", "", p)), None)
            if got:
                return got
        star = next((r for pp, r in opts if pp == "*"), None)
        return star or (opts[0][1] if opts else kviet.get(ch, ""))

    def hanviet(word, entry):
        pin, trad = (entry[0], entry[2]) if entry else ("", word)
        sy = pin.split() if pin and len(pin.split()) == len(word) else [None] * len(word)
        if len(trad) != len(word):
            trad = word
        return " ".join(hv_char(t, p) or hv_char(w, p) for w, t, p in zip(word, trad, sy)).strip()

    def make_entry(word, pinyin, pos, lv):
        k = key_marked(pinyin.split("/")[0])
        ent = next((e for e in ce.get(word, []) + cv.get(word, []) if key_num(e[0]) == k), None) \
            or next(iter(ce.get(word, []) + cv.get(word, [])), None)
        vi = pick(cv.get(word, []), k, BAD_VI, 4, 90)
        lt = ", ".join(dict.fromkeys(re.findall(r"[|,:]?([一-鿿])\[", " ".join(re.findall(r"LT:([^;]*)", vi)))))
        vi = re.sub(r";?\s*LT:[^;]*", "", vi).strip("; ")
        en = pick(ce.get(word, []), k, BAD_EN, 3, 60)
        return {"w": word, "p": pinyin, "l": lv, "t": pos, "hv": hanviet(word, ent), "lt": lt, "vi": vi, "en": en}

    # 1) Đại cương thi 2025: l = cấp 1–6, 7 = bậc 7–9
    vocab = []
    with open(SYL / "词汇.csv", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            lv = {**LEVELS, "七-九级": 7}.get(re.split(r"[（(]", row["级别"])[0])
            vocab.append(make_entry(re.sub(r"\d+$", "", row["词语"]), row["拼音"].strip(), row["词性"].strip(), lv))

    # 2) Tiêu chuẩn 2021 (GF0025-2021, danh sách ivankra/hsk30): l21 = cấp 1–6, 7 = bậc 7–9, 0 = không có
    POS21 = {"V": "动", "N": "名", "Adj": "形", "Adv": "副", "Num": "数", "M": "量", "Pron": "代", "Prep": "介",
             "Conj": "连", "Part": "助", "Int": "叹", "Onom": "拟声", "Aux": "助动"}
    std21 = glob.glob(str(SRC / "std2021" / "ivankra" / "hsk30-*" / "hsk30.csv"))[0]
    # Ghép theo từng MỤC (từ đồng tự khác nghĩa được tính riêng như danh sách gốc)
    by_word = {}
    for v in vocab:
        v["l21"] = 0
        by_word.setdefault(v["w"], []).append(v)
    rows21 = []
    with open(std21, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            w = re.sub(r"（[^）]*）|\([^)]*\)", "", re.split(r"[|｜]", row["Simplified"])[0]).strip()
            l = 7 if row["Level"].startswith("7") else int(row["Level"])
            rows21.append((l, w, row["Pinyin"], "、".join(POS21.get(p, p) for p in row["POS"].split("/") if p)))
    for l, w, p, pos in sorted(rows21, key=lambda r: r[0]):
        free = next((v for v in by_word.get(w, []) if not v["l21"]), None)
        if free is None:
            free = make_entry(w, p, pos, 0)
            vocab.append(free)
            by_word.setdefault(w, []).append(free)
        free["l21"] = l
    # Giữ TOÀN BỘ: 11.000 mục đại cương 2025 (cả bậc 7–9) + các mục chỉ có trong chuẩn 2021
    miss_vi = sum(1 for v in vocab if not v["vi"])
    print("Tiêu chuẩn 2021 theo cấp (1–6, 7–9):", [sum(1 for v in vocab if v["l21"] == k) for k in range(1, 8)],
          "| dòng gốc:", [sum(1 for r in rows21 if r[0] == k) for k in range(1, 8)])

    # Bảng 3.088 chữ HSK (认读字, cả bậc 7–9) kèm bộ thủ, pinyin, nghĩa – để tra khi bấm vào một chữ
    chars = []
    with open(SYL / "汉字.csv", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            lv = {**LEVELS, "七-九级": 7}.get(row["级别"])
            if lv:
                c = row["汉字"]
                ent = next(iter(cv.get(c, []) + ce.get(c, [])), None)
                pin = kmand.get(c, "")
                pk = key_marked(pin) if pin else (key_num(ent[0]) if ent else ("", ""))
                chars.append({"c": c, "l": lv, "r": rad.get(c, 0), "s": strokes.get(c, 0), "p": pin,
                              "vi": pick(cv.get(c, []), pk, BAD_VI, 4, 80) or pick(ce.get(c, []), pk, BAD_EN, 3, 60),
                              "hv": ", ".join(dict.fromkeys(r for _, r in hv.get(c) or hv.get(trad_of.get(c, c), [])))[:30]
                              or kviet.get(c, "")})

    # Từ điển phụ cho bài đọc/đề: mọi mục CVDICT ≤ 4 chữ (lọc sau ở build.py theo chữ thực dùng)
    (OUT / "vocab.json").write_text(json.dumps(vocab, ensure_ascii=False), encoding="utf-8")
    (OUT / "chars.json").write_text(json.dumps(chars, ensure_ascii=False), encoding="utf-8")
    print(f"vocab {len(vocab)} (thiếu nghĩa Việt {miss_vi}), chars {len(chars)}")
    print("Đại cương 2025 theo cấp (1–6, 7–9):", [sum(1 for v in vocab if v["l"] == k) for k in range(1, 8)])
    print("chữ theo cấp:", [sum(1 for c in chars if c["l"] == k) for k in range(1, 8)],
          "thiếu nghĩa:", [c["c"] for c in chars if not c["vi"]][:20])
    print("thiếu HV:", sum(1 for v in vocab if "" in v["hv"].split(" ") or not v["hv"]))
    print("chỉ có trong chuẩn 2021:", sum(1 for v in vocab if v["l"] == 0),
          [v["w"] + str(v["l21"]) for v in vocab if v["l"] == 0][:30])


if __name__ == "__main__":
    main()
