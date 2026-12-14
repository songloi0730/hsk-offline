"""Đóng gói toàn bộ dữ liệu vào 1 file HTML chạy offline.

Chạy:
  python -I build/build_vocab.py      (chỉ cần khi đổi nguồn từ vựng)
  python -I build/build.py            -> dist/HocHSK-v1.0.YYMMDD.html + dist/de-thi-chinh-thuc/
  python -I build/build.py --check    (chỉ kiểm tra dữ liệu đề/bài đọc, không ghi file)
"""
import csv
import datetime
import glob
import json
import random
import re
import subprocess
import unicodedata
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from textlib import HAN, DICT_SRC, HERE, load_lexicon, load_vocab, parse_readings, segment  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
DATA = HERE / "data"
DIST = HERE / "dist"
SYL = Path(glob.glob(str(HERE / "_src" / "hsk" / "hsk-*"))[0])
LEVELS = {"一级": 1, "二级": 2, "三级": 3, "四级": 4, "五级": 5, "六级": 6}
VI_LETTERS = re.compile(r"[ăâđêôơưàáạảãằắặẳẵầấậẩẫèéẹẻẽềếệểễìíịỉĩòóọỏõồốộổỗờớợởỡùúụủũừứựửữỳýỵỷỹ]", re.I)
# Chữ đa âm đứng một mình: chọn âm thường gặp nhất trong văn bản
POLY = {"了": "le", "的": "de", "得": "de", "地": "de", "着": "zhe", "还": "hái", "都": "dōu", "行": "xíng",
        "长": "cháng", "为": "wèi", "只": "zhǐ", "种": "zhǒng", "少": "shǎo", "好": "hǎo", "要": "yào",
        "看": "kàn", "教": "jiāo", "觉": "jué", "便": "biàn", "重": "zhòng", "和": "hé", "会": "huì",
        "没": "méi", "说": "shuō", "过": "guò", "大": "dà", "一": "yī", "不": "bù", "处": "chù",
        "发": "fā", "数": "shù", "干": "gàn", "相": "xiāng", "当": "dāng", "差": "chà", "空": "kōng",
        "背": "bèi", "调": "diào", "转": "zhuǎn", "倒": "dào", "假": "jià", "种": "zhǒng", "解": "jiě"}
TONE = {"a": "āáǎà", "e": "ēéěè", "i": "īíǐì", "o": "ōóǒò", "u": "ūúǔù", "ü": "ǖǘǚǜ"}


def num_to_mark(p):
    """'xue2 xi2' -> 'xuéxí' (theo quy tắc đặt dấu chuẩn)."""
    out = []
    for syl in p.replace("u:", "ü").split():
        m = re.match(r"^([a-zü]+)([1-5])$", syl, re.I)
        if not m:
            out.append(syl)
            continue
        s, t = m.group(1), int(m.group(2))
        if t == 5:
            out.append(s.lower())
            continue
        low = s.lower()
        idx = next((low.index(v) for v in "ae" if v in low), None)
        if idx is None:
            idx = low.index("ou") if "ou" in low else max(i for i, c in enumerate(low) if c in "iouü")
        c = low[idx]
        out.append(low[:idx] + TONE[c][t - 1] + low[idx + 1:])
    return "".join(out)


def load_cv():
    d = {}
    rx = re.compile(r"^(\S+) (\S+) \[([^\]]*)\] /(.*)/\s*$")
    with open(DICT_SRC / "CVDICT.u8", encoding="utf-8") as f:
        for line in f:
            m = rx.match(line)
            if m and not line.startswith("#"):
                _, simp, pin, defs = m.groups()
                if pin[:1].isupper() and simp in d:
                    continue
                senses = [s for s in defs.split("/") if s and not s.startswith(("họ ", "biến thể", "LT:"))]
                if simp not in d or (d[simp][0][:1].isupper() and not pin[:1].isupper()):
                    d[simp] = (pin, "; ".join(senses[:3])[:80])
    return d


MARKED = {c: (b, t + 1) for b, s in TONE.items() for t, c in enumerate(s)}


def split_pinyin(p, n, valid):
    """Tách pinyin có dấu thành đúng n âm tiết hợp lệ -> [(âm, thanh 0..4)] hoặc None.
    0 = thanh nhẹ. Dùng để biết chữ thứ k của từ đọc thanh mấy."""
    base, tones = "", []
    for ch in unicodedata.normalize("NFC", p.lower()):
        if ch in MARKED:
            b, t = MARKED[ch]
            base += "v" if b == "ü" else b
            tones.append(t)
        elif ch == "ü":
            base += "v"
            tones.append(0)
        elif "a" <= ch <= "z":
            base += ch
            tones.append(0)
    L = len(base)
    memo = {}

    def go(i, k):
        if i == L:
            return [] if k == n else None
        if k == n or (i, k) in memo:
            return memo.get((i, k))
        res = None
        for j in range(min(L, i + 6), i, -1):
            if base[i:j] in valid:
                rest = go(j, k + 1)
                if rest is not None:
                    res = [(base[i:j], max(tones[i:j]))] + rest
                    break
        memo[(i, k)] = res
        return res
    return go(0, 0)


def build_sandhi(vocab, cv):
    """Biến điệu: 一/不 đọc thanh mấy trong từ (lấy theo pinyin đại cương – đã ghi sẵn biến điệu),
    và hai thanh 3 liền nhau (từ 2 chữ: chữ đầu đọc thành thanh 2). -> [chỉ số từ, vị trí chữ, thanh đọc]"""
    valid = set()
    for pin, _ in cv.values():
        for s in pin.lower().replace("u:", "v").split():
            s = re.sub(r"[1-5]$", "", s)
            if s.isalpha():
                valid.add(s)
    valid |= {"r"}  # 儿化 viết liền: 一点儿 yìdiǎnr
    out = []
    for i, v in enumerate(vocab):
        lv = min(x for x in (v["l"] or 9, v["l21"] or 9))
        if lv > 6 or not v["p"]:
            continue
        w = v["w"]
        if "一" in w or "不" in w:
            syl = split_pinyin(v["p"], len(w), valid)
            if syl is None:
                continue
            for k, c in enumerate(w):
                if c not in "一不" or syl[k][0] != ("yi" if c == "一" else "bu"):
                    continue
                t = syl[k][1]
                if k == len(w) - 1:  # cuối từ: 统一 tǒngyī, 不 đứng riêng – đọc nguyên thanh
                    ok = t == (1 if c == "一" else 4)
                else:
                    nt = syl[k + 1][1]  # thanh của âm tiết theo sau
                    # một số mục (bảng 2021/7–9) ghi 一 nguyên thanh 1 dù đọc yí/yì -> chỉ giữ mục khớp quy tắc
                    rule = 2 if nt == 4 else 4 if nt in (1, 2, 3) else None
                    ok = t == rule or (c == "不" and t == 0)  # 不 giữa 来不及/对不起 đọc nhẹ
                if ok:
                    out.append([i, k, t, syl[k][0]])
        elif len(w) == 2 and w in cv and re.fullmatch(r"\S+3 \S+3", cv[w][0]):
            syl = split_pinyin(v["p"], 2, valid)
            if syl and syl[0][1] == 3 and syl[1][1] == 3:
                out.append([i, 0, 2, syl[0][0]])
    seen, uniq = set(), []  # từ có ở cả hai bảng chuẩn -> chỉ giữ một mục
    for it in out:
        key = (vocab[it[0]]["w"], it[1])
        if key not in seen:
            seen.add(key)
            uniq.append(it)
    return uniq


def load_factory(vocab_map, cv):
    """Tiếng Trung xưởng: thuật ngữ dùng chung với dự án tu-dien-offline + mẫu câu tự soạn."""
    terms, seen = [], set()
    for fn in sorted((DICT_SRC.parent / "data").glob("thuat-ngu-*.tsv")):
        for line in fn.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.startswith("#"):
                continue
            c = (line.split("\t") + [""] * 5)[:5]
            zh, pin, vi, en, grp = (x.strip() for x in c)
            if not zh or not vi or zh in seen:
                continue
            seen.add(zh)
            if pin:
                pin = num_to_mark(pin)
            elif zh in vocab_map:
                pin = vocab_map[zh]["p"]
            elif zh in cv:
                pin = num_to_mark(cv[zh][0])
            else:  # ghép từng chữ
                pin = "".join(num_to_mark(cv[ch][0]) if ch in cv else ch for ch in zh)
            lv = vocab_map[zh]["l"] if zh in vocab_map else 0
            terms.append([zh, pin, vi, en, grp or "Khác", lv])
    phrases = []
    with open(DATA / "mau-cau-xuong.tsv", encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            phrases.append([r["nhom"], r["zh"].strip(), r["vi"].strip()])
    return terms, phrases


def to_pinyin(text, lex, vocab_map, cv):
    """Pinyin cho cụm/câu ngắn: tách từ rồi lấy pinyin của từng từ (đại cương trước, CVDICT sau)."""
    out = []
    for t in segment(text, lex):
        if not HAN.search(t):
            continue
        if t in vocab_map and vocab_map[t]["p"]:
            out.append(vocab_map[t]["p"])
        elif t in cv:
            out.append(num_to_mark(cv[t][0]))
        else:
            out.append("".join(num_to_mark(cv[c][0]) if c in cv else c for c in t))
    return " ".join(out)


def load_confusables(seg):
    """data/de-nham.txt -> [[loại, tiêu đề, cấp, [giải thích], [[từ tách, dịch]], [[câu tách, đáp án, sai...]]]]"""
    groups, cur = [], None
    for n, line in enumerate((DATA / "de-nham.txt").read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("@@"):
            kind, title, lv = (x.strip() for x in line[2:].split("|"))
            assert kind in ("Nghĩa", "Chữ"), (n, kind)
            cur = [kind, title, int(lv), [], [], []]
            groups.append(cur)
        elif line.startswith("* "):
            cur[3].append(line[2:].strip())
        elif line.startswith("= "):
            zh, vi = (x.strip() for x in line[2:].split("|"))
            cur[4].append([seg(zh), vi])
        elif line.startswith("- "):
            parts = [x.strip() for x in line[2:].split("|")]
            assert len(parts) >= 3 and "___" in parts[0], (n, line)
            assert len(set(parts[1:])) == len(parts) - 1, (n, "phương án trùng")
            cur[5].append([seg(parts[0]), *parts[1:]])
        else:
            raise ValueError(f"de-nham.txt dòng {n}: không hiểu '{line}'")
    return groups


def read_tsv(name):
    with open(DATA / name, encoding="utf-8") as f:  # cột có dấu " (bẫy dịch sát chữ) -> tắt xử lý ngoặc kép
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def load_idioms(seg, lex, vocab_map, cv, chars_hv):
    """Thành ngữ: [chữ, pinyin, Hán Việt, cấp (0 = ngoài đại cương), nghĩa, tương đương Việt, ví dụ tách, dịch]"""
    out = []
    for r in read_tsv("thanh-ngu.tsv"):
        cy = r["cy"].strip()
        v = vocab_map.get(cy)
        # cột hv: sửa tay khi âm ghép tự động sai (chữ nhiều âm Hán Việt: 塞 tái/tắc, 长 trường/trưởng…)
        hv = (r.get("hv") or "").strip() or (v["hv"] if v and v["hv"] else " ".join(chars_hv.get(c, "?") for c in cy))
        assert cy in r["vi_du"], f"thành ngữ {cy}: câu ví dụ không chứa thành ngữ"
        out.append([cy, to_pinyin(cy, lex, vocab_map, cv) if not v else v["p"], hv, (v["l"] if v else 0) or 0,
                    r["nghia"].strip(), r["tuong_duong"].strip(), seg(r["vi_du"].strip()), r["dich"].strip()])
    assert len({x[0] for x in out}) == len(out), "thành ngữ trùng"
    return out


def load_colloquial(seg, lex, vocab_map, cv):
    """Câu khẩu ngữ: [nhóm, câu, pinyin, nghĩa, hiểu sát chữ (bẫy), ví dụ tách, dịch]"""
    return [[r["nhom"].strip(), r["cau"].strip(), to_pinyin(r["cau"], lex, vocab_map, cv), r["nghia"].strip(),
             r["bay"].strip(), seg(r["vi_du"].strip()), r["dich"].strip()] for r in read_tsv("khau-ngu.tsv")]


def load_lessons(name="phat-am.txt"):
    """data/phat-am.txt, data/viet-huong-dan.txt -> [[tiêu đề, [[loại 'p'|'ul'|'table', nội dung]]]]"""
    lessons = []
    for line in (DATA / name).read_text(encoding="utf-8").splitlines():
        line = line.rstrip()
        if not line or line.startswith("# "):
            continue
        if line.startswith("## "):
            lessons.append([line[3:].strip(), []])
            continue
        blocks = lessons[-1][1]
        if line.startswith("| "):
            row = [c.strip() for c in line.strip("|").split("|")]
            if blocks and blocks[-1][0] == "table":
                blocks[-1][1].append(row)
            else:
                blocks.append(["table", [row]])
        elif line.startswith("- "):
            if blocks and blocks[-1][0] == "ul":
                blocks[-1][1].append(line[2:].strip())
            else:
                blocks.append(["ul", [line[2:].strip()]])
        else:
            blocks.append(["p", line.strip()])
    return lessons


# số chữ tối thiểu của từng dạng đề viết: HSK5 tranh/chude (+ tu dạng 2.0), HSK4 doan80, HSK6 ungdung/chude6
WRITE_KINDS = {"tranh": 100, "chude": 200, "tu": 80, "doan80": 80, "ungdung": 150, "chude6": 300}


def load_writing(seg):
    """data/de-viet.txt -> [[dạng, đề Trung (tách từ), đề Việt, [tranh/yêu cầu], [gợi ý từ], [đoạn mẫu], [đoạn dịch], [ghi chú]]]"""
    out, cur = [], None
    for n, line in enumerate((DATA / "de-viet.txt").read_text(encoding="utf-8").splitlines(), 1):
        line = line.rstrip()
        if not line or line.startswith("# "):
            continue
        if line.startswith("@@ "):
            kind, zh, vi = [x.strip() for x in line[3:].split("|")]
            assert kind in WRITE_KINDS, f"de-viet.txt:{n}: dạng lạ {kind}"
            cur = [kind, zh, vi, [], [], [], [], []]
            out.append(cur)
            continue
        tag, _, text = line.partition(" ")
        slot = {"-": 3, "+": 4, ">": 5, "=": 6, "!": 7}.get(tag)
        assert cur is not None and slot is not None, f"de-viet.txt:{n}: dòng không đúng mẫu: {line}"
        cur[slot].append(text.strip())
    for w in out:
        assert len(w[5]) == len(w[6]), f"de-viet.txt '{w[1]}': lệch số đoạn mẫu/dịch"
        nhan = sum(len(HAN.findall(p)) for p in w[5])
        assert nhan >= WRITE_KINDS[w[0]], f"de-viet.txt '{w[1]}': bài mẫu chỉ {nhan} chữ Hán"
        if w[0] == "tranh":
            assert len(w[3]) == 4, f"de-viet.txt '{w[1]}': cần đúng 4 tranh"
        w[1] = seg(w[1])
        w[5] = [seg(p) for p in w[5]]
    return out


# Câu Tatoeba bỏ ra: khẳng định sai/bôi nhọ về người thật
TATOEBA_SKIP = {"特朗普杀了爱泼斯坦。"}
NO_BLANK = set("了的吗呢吧着过们得地个子儿啊么")  # trợ từ, thanh nhẹ: không đem ra làm chữ cần điền
SAME_USE = [set("他她它"), set("的地得")]           # chữ đồng âm thay được cho nhau trong câu -> không làm phương án nhiễu
PREP = {"在", "从", "给", "跟", "对", "比", "把", "被", "向", "往", "离"}  # giới từ: dính với từ đứng sau
NUM = re.compile(r"^[一二三四五六七八九十百千万两几零半第\d]+$")      # số đếm: dính với lượng từ/số đứng sau
# sắp xếp câu: không tách trợ từ, dấu phẩy, phương vị từ (里/上…) khỏi từ đứng trước
NO_CUT = NO_BLANK | {"吗", "呢", "吧", "，", "里", "上", "下", "中", "外", "以后", "以前", "的时候"}


def gen_drills(trans, vocab_map, chars, cv):
    """Bài luyện Viết tự sinh từ câu cấu trúc (g) và bài đọc (r):
    fill  = [cấp, tokens, vị trí token, vị trí chữ, pinyin chữ, [đúng, nhiễu…], câu Việt]   (viết chữ theo pinyin, HSK1–3)
    order = [cấp, tokens, [chỗ cắt], câu Việt]                                              (sắp xếp câu, HSK1–5)"""
    rnd = random.Random(20261207)
    valid = set()
    for pin, _ in cv.values():
        for x in pin.lower().replace("u:", "v").split():
            x = re.sub(r"[1-5]$", "", x)
            if x.isalpha():
                valid.add(x)

    def base(p):
        return "".join(("v" if MARKED[ch][0] == "ü" else MARKED[ch][0]) if ch in MARKED else ("v" if ch == "ü" else ch)
                       for ch in unicodedata.normalize("NFC", re.split(r"[/,，; ]", p.strip())[0].lower()))
    by_base, by_rad = {}, {}
    for c in chars:
        if c["l"] <= 4 and c["p"]:
            by_base.setdefault(base(c["p"]), []).append(c["c"])
            by_rad.setdefault(c["r"], []).append(c)
    cinfo = {c["c"]: c for c in chars}
    pool, seen = {}, set()
    for t in trans:
        if t[3] in "gr" and "".join(t[1]) not in seen:  # không lấy câu Tatoeba: chất lượng không đều
            seen.add("".join(t[1]))
            pool.setdefault(t[0], []).append(t)
    fill, order = [], []
    for lv in sorted(pool):
        sents = pool[lv][:]
        rnd.shuffle(sents)
        nf = no = 0
        for lvl, toks, vi, *_ in sents:
            text = "".join(toks)
            nh = len(HAN.findall(text))
            # --- điền chữ theo pinyin
            if lv <= 3 and nf < 150 and 5 <= nh <= 28:
                cand = []
                for ti, tk in enumerate(toks):
                    v = vocab_map.get(tk)
                    if not v or not v["l"] or v["l"] > lv or not all(HAN.match(ch) for ch in tk) or len(tk) > 3:
                        continue
                    syl = split_pinyin(v["p"].split("/")[0], len(tk), valid)
                    if not syl:
                        continue
                    for ci, ch in enumerate(tk):
                        if ch not in NO_BLANK and ch in cinfo:
                            cand.append((v["l"] == lv, ti, ci, ch, syl[ci]))
                best = [c for c in cand if c[0]] or cand
                rnd.shuffle(best)
                for _, ti, ci, ch, (b, tone) in best:
                    ban = {ch} | next((g for g in SAME_USE if ch in g), set())
                    homo = [x for x in by_base.get(b, []) if x not in ban]
                    rnd.shuffle(homo)
                    rad = [x["c"] for x in by_rad.get(cinfo[ch]["r"], []) if x["c"] not in ban and x["c"] not in homo and x["l"] <= max(lv + 1, 2)]
                    rnd.shuffle(rad)
                    wrong = (homo + rad)[:3]
                    if len(wrong) == 3:
                        fill.append([lv, toks, ti, ci, num_to_mark(b.replace("v", "ü") + str(tone or 5)), [ch] + wrong, vi])
                        nf += 1
                        break
            # --- sắp xếp câu: một mệnh đề, không dấu câu giữa câu
            lo, hi = {1: (5, 14), 2: (6, 16), 3: (7, 20)}.get(lv, (9, 28))
            body = toks[:-1]
            if lv <= 5 and no < 150 and lo <= nh <= hi and toks[-1] in ("。", "？", "！") and len(body) >= 4                     and all(all(HAN.match(ch) for ch in tk) or tk == "，" for tk in body)                     and body[0] != "，" and body.count("，") <= 1:
                k = 4 if lv <= 2 else 5
                k = min(k, len(body))
                cuts_ok = [i for i in range(1, len(body))
                           if body[i] not in NO_CUT and body[i - 1] not in PREP and not NUM.match(body[i - 1])]
                if len(cuts_ok) >= k - 1:
                    best = None  # thử nhiều cách cắt, giữ cách có các mảnh dài đều nhau nhất
                    for _ in range(40):
                        cuts = sorted(rnd.sample(cuts_ok, k - 1))
                        edges = [0] + cuts + [len(body)]
                        chunks = ["".join(body[a:b]) for a, b in zip(edges, edges[1:])]
                        if len(set(chunks)) == len(chunks):
                            score = max(map(len, chunks)) - min(map(len, chunks))
                            if best is None or score < best[0]:
                                best = (score, cuts)
                    if best:
                        order.append([lv, toks, best[1], vi])
                        no += 1
    return fill, order


def build_dict(tokens, vocab_map, cv):
    """token -> [pinyin, nghĩa Việt, mức HSK (0 = ngoài đại cương)]."""
    out = {}
    for t in tokens:
        if t in out or not HAN.match(t):
            continue
        v = vocab_map.get(t)
        if v:
            out[t] = [POLY.get(t, v["p"].split("/")[0]), v["vi"] or v["en"], v["l"]]
        elif t in cv:
            out[t] = [POLY.get(t, num_to_mark(cv[t][0])), cv[t][1], 0]
        else:  # ghép từ từng chữ
            parts = [vocab_map.get(c, {}).get("p") or (num_to_mark(cv[c][0]) if c in cv else "") for c in t]
            out[t] = ["".join(POLY.get(c, p) for c, p in zip(t, parts)), "", 0]
    return out


def parse_exams(path, level):
    exams, ex, sec, passage = [], None, None, None
    for ln, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        if line.startswith("###"):
            ex = {"t": line[3:].strip(), "l": level, "s": []}
            exams.append(ex)
        elif line.startswith("S:"):
            sec = {"n": line[2:].strip(), "g": []}
            ex["s"].append(sec)
            passage = None
        elif line.startswith("P:"):
            passage = {"p": line[2:].strip(), "q": []}
            sec["g"].append(passage)
        elif line.startswith("Q:"):
            m = re.match(r"^Q:\s*(.*?)\s*=>\s*([A-D])\s*//\s*(.*)$", line)
            if not m:
                raise SystemExit(f"{path}:{ln} sai cú pháp câu hỏi")
            body, ans, expl = m.groups()
            parts = [p.strip() for p in re.split(r"\s*\|\s*", body)]
            stem, opts = parts[0], parts[1:]
            if len(opts) < 3 or len(set(opts)) != len(opts):
                raise SystemExit(f"{path}:{ln} phương án thiếu/trùng: {opts}")
            ai = "ABCD".index(ans)
            if ai >= len(opts):
                raise SystemExit(f"{path}:{ln} đáp án {ans} vượt số phương án")
            for txt in [stem, *opts, sec["n"], passage["p"] if passage else ""]:
                if VI_LETTERS.search(txt):
                    raise SystemExit(f"{path}:{ln} có chữ tiếng Việt lẫn trong phần tiếng Trung: {txt[:40]}")
            correct = opts[ai]
            rnd = random.Random(f"{ex['t']}|{stem}|{len(sec['g'])}")
            rnd.shuffle(opts)
            q = {"q": stem, "o": opts, "a": opts.index(correct), "e": expl}
            if passage is None:
                passage = {"p": "", "q": []}
                sec["g"].append(passage)
            passage["q"].append(q)
    return exams


def pdf_text(path):
    return subprocess.run(["pdftotext", "-enc", "UTF-8", "-raw", str(path), "-"],
                          capture_output=True, check=True).stdout.decode("utf-8")


def parse_key(text):
    """Đáp án dạng '一、听 力 / 第一部分 / 1．C 2．A …' -> [{n, p:[{n, q:[[số, đáp án]]}]}]."""
    secs, sec, part = [], None, None
    for line in text.splitlines():
        line = line.strip()
        if not line or re.fullmatch(r"-\s*\d+\s*-", line) or "参考答案" in line or "样卷答案" in line:
            continue
        m = re.match(r"^[一二三]、\s*(.+)$", line)
        if m:
            sec = {"n": m.group(1).replace(" ", ""), "p": []}
            secs.append(sec)
            part = None
            continue
        if re.fullmatch(r"第[一二三四五]部分", line):
            part = {"n": line, "q": []}
            sec["p"].append(part)
            continue
        if sec is None:
            continue
        if part is None:  # phần không chia "第x部分"
            part = {"n": "", "q": []}
            sec["p"].append(part)
        toks = re.findall(r"(\d+)\s*[．.]\s*(\S+?)(?=\s+\d+\s*[．.]|\s*$)", line)
        if len(toks) > 1 or (toks and len(toks[0][1]) <= 4):
            part["q"] += [[int(n), a] for n, a in toks if "略" not in a]
        else:
            m = re.match(r"^(\d+)\s*[．.]\s*(.+)$", line)
            if m and "略" not in m.group(2):
                part["q"].append([int(m.group(1)), m.group(2).strip()])
    for s in secs:
        s["p"] = [p for p in s["p"] if p["q"]]
        for p in s["p"]:
            ans = [a for _, a in p["q"]]
            if all(a in "√×" for a in ans):
                p["k"], p["o"] = "c", ["√", "×"]
            elif all(len(a) == 1 and a in "ABCDEF" for a in ans):
                p["k"], p["o"] = "c", list("ABCDEF" if max(ans) > "D" else "ABCD")
            elif all(len(a) <= 4 for a in ans):
                p["k"] = "x"  # gõ ngắn, chấm tự động (điền chữ, thứ tự BAC…)
            else:
                p["k"] = "t"  # câu tự viết: hiện đáp án tham khảo
    return [s for s in secs if s["p"]]


def load_manual_keys():
    """Đáp án gõ tay cho đề bản scan (không có lớp chữ): data/dap-an-moni.txt (file riêng, không lên repo),
    khối "### <thư mục>/<tên đề>"; dòng "#nhom <thư mục> | <tên nhóm> | <ghi chú>" khai báo nhóm đề."""
    keys, cur, groups = {}, None, []
    f = DATA / "dap-an-moni.txt"
    if not f.exists():
        return {}, groups
    for line in f.read_text(encoding="utf-8").splitlines():
        if line.startswith("#nhom "):
            groups.append(tuple(x.strip() for x in line[6:].split("|", 2)))
        elif line.startswith("### "):
            cur = line[4:].strip()
            keys[cur] = []
        elif cur and not line.startswith("#"):
            keys[cur].append(line)
    return {k: "\n".join(v) for k, v in keys.items()}, groups


def load_official(root):
    manual, extra = load_manual_keys()
    out = []
    sample_info = {}  # thời gian chuẩn HSK 3.0 theo cấp (lấy từ đề mẫu CTI) cho đề scan không đọc được chữ
    for gid, title, note in OFFICIAL_GROUPS[:1] + extra + OFFICIAL_GROUPS[1:]:
        for pdf in sorted((root / gid).glob("*.pdf")):
            if re.search(r"-(dap-an|loi-thoai|giai-thich)$", pdf.stem):
                continue
            lv = int(re.search(r"(?:HSK|H)(\d)", pdf.stem).group(1))
            oid = f"{gid}/{pdf.stem}"
            paper = pdf_text(pdf)
            keyfile = pdf.with_name(pdf.stem + "-dap-an.pdf")
            if oid in manual:
                key = manual[oid]
            elif keyfile.exists():
                key = pdf_text(keyfile)
            else:  # đáp án in ở cuối file đề
                m = list(re.finditer(r"答\s*案\s*\n\s*一、", paper))
                key = paper[m[-1].start():] if m else ""
            s = parse_key(key)
            if not s:
                raise SystemExit(f"{pdf}: không trích được đáp án")
            info = [[a, int(b), int(c)] for a, b, c in re.findall(r"(听力|阅读|书写|写作)（(\d+)\s*题，约?\s*(\d+)\s*分钟）", paper)]
            if gid == "HSK3.0":
                sample_info[lv] = info
            info = info or sample_info.get(lv, [])
            mp3, trf, jx = (pdf.with_name(pdf.stem + suf) for suf in (".mp3", "-loi-thoai.pdf", "-giai-thich.pdf"))
            m = re.match(r"HSK\d-de(\d)$", pdf.stem)
            name = (pdf.stem if pdf.stem.startswith("H") and pdf.stem[1].isdigit()
                    else f"Đề thi thử {m.group(1)}" if m else f"Đề mẫu HSK{lv}")
            out.append({"id": oid, "v": gid, "g": title, "gn": note, "n": name, "l": lv,
                        "pdf": f"{gid}/{pdf.name}", "key": f"{gid}/{keyfile.name}" if keyfile.exists() else "",
                        "mp3": f"{gid}/{mp3.name}" if mp3.exists() else "",
                        "trf": f"{gid}/{trf.name}" if trf.exists() else "",
                        "jx": f"{gid}/{jx.name}" if jx.exists() else "",
                        "tr": trf.exists() or bool(re.search(r"听力材料|现在开始第", paper)),
                        "info": info, "s": s})
    unused = set(manual) - {o["id"] for o in out}
    if unused:
        raise SystemExit(f"dap-an-moni.txt có đáp án cho đề không tồn tại: {sorted(unused)}")
    return out


OFFICIAL_GROUPS = [
    ("HSK3.0", "Đề mẫu HSK 3.0 – chuẩn mới (CTI 2025) ⭐",
     "Đề mẫu công bố cùng đại cương 2025, dạng đề thi từ 12/2026. Có file đáp án và âm thanh; không in lời thoại phần nghe."),
    ("HSK2.0-de-luyen", "Đề luyện thi H?1001–H?1005 (Hanban phát hành)",
     "Bộ đề luyện thi HSK 2.0 Hanban phát hành miễn phí (bản PDF của Viện Khổng Tử LSE, Sishu Mandarin, Mandarin Mania). "
     "Có đáp án và lời thoại phần nghe ở cuối file."),
    ("HSK2.0-de-thi-2013", "Đề thi thật đã công bố – năm 2013 (H?1327–H?1332)",
     "Đề thi HSK 2.0 các kỳ năm 2013, bản PDF đăng công khai trên Mandarin Mania. Có đáp án ở cuối file; không in lời thoại phần nghe."),
    ("HSK2.0", "Đề mẫu HSK 2.0 – bộ 1 (CTI)", "Đề mẫu dạng thi cũ, có đáp án và lời thoại phần nghe ở cuối file."),
    ("HSK2.0-mau2", "Đề mẫu HSK 2.0 – bộ 2 (CTI)", "Đề mẫu dạng thi cũ (download.chinesetest.cn), có đáp án; không in lời thoại."),
]

MZ_SECTIONS = [("fill_in_blank", "阅读 第一部分：选词填空"), ("reading_ordering", "阅读 第二部分：排列顺序"),
               ("reading_comprehension", "阅读 第三部分：阅读理解"), ("writing_construction", "书写：完成句子")]


def load_mandarin_zone():
    """Đề HSK4 do Mandarin Zone tự soạn (CC BY-NC-SA 4.0) – chỉ phần Đọc + Viết (phần nghe cần audio trực tuyến)."""
    out = []
    for i, fn in enumerate(sorted((DATA / "mandarin-zone").glob("test-*.json")), 1):
        d = json.loads(fn.read_text(encoding="utf-8"))
        secs = []
        for typ, name in MZ_SECTIONS:
            groups = []
            for q in (q for q in d["questions"] if q["type"] == typ):
                text = q.get("text", "").strip()
                if "图" in text or q.get("image"):  # câu nhìn tranh: ảnh chỉ có trên mạng
                    continue
                text = re.sub(r"^\d+\s*[.．]\s*|^(完成句子|组句|请将下列词语组成正确的句子)[：:]\s*", "", text).strip()
                opts = [re.sub(r"^[A-F][.．、]?\s+|^[A-F]\.\s*", "", o).strip() for o in q["options"]]
                passage = ""
                if typ == "reading_comprehension" and "★" in text:
                    passage, _, rest = text.partition("★")
                    text = "★" + rest.strip()
                    passage = passage.strip()
                if typ == "reading_ordering":
                    text = text.replace("排列顺序：", "").strip()
                item = {"q": text, "e": q.get("explanation", "")}
                if typ == "writing_construction":
                    item["q"] = re.sub(r"^\d+\s*[.．]\s*|^(完成句子|组句|请将下列词语组成正确的句子)[：:]\s*", "", text).strip()
                    item["w"] = opts[q["correct_answer_index"]]
                else:
                    item["o"], item["a"] = opts, q["correct_answer_index"]
                groups.append({"p": passage, "q": [item]})
            if groups:
                secs.append({"n": name, "g": groups})
        out.append({"t": f"Mandarin Zone HSK4 – Đề {i}", "l": 4, "src": "mz", "s": secs})
    return out


def main():
    check_only = "--check" in sys.argv
    vocab = load_vocab()
    vocab_map = {}
    for v in vocab:  # từ ngoài đại cương 2025 (l = 0) xếp sau
        if v["w"] not in vocab_map or (v["l"] or 9) < (vocab_map[v["w"]]["l"] or 9):
            vocab_map[v["w"]] = v

    # ---- Đề luyện
    exams = []
    for lv in (3, 4, 5):
        for fn in sorted((DATA / "de-luyen").glob(f"hsk{lv}-*.txt")):
            exams += parse_exams(fn, lv)
    nq = sum(len(g["q"]) for e in exams for s in e["s"] for g in s["g"])
    pos = [0, 0, 0, 0]
    for e in exams:
        for s in e["s"]:
            for g in s["g"]:
                for q in g["q"]:
                    pos[q["a"]] += 1
    print(f"Đề luyện: {len(exams)} đề, {nq} câu; phân bố đáp án A-D: {pos}")
    mz = load_mandarin_zone()
    print(f"Mandarin Zone: {len(mz)} đề, {sum(len(g['q']) for e in mz for s in e['s'] for g in s['g'])} câu")
    exams += mz

    # ---- Bài đọc
    readings = {lv: parse_readings(DATA / "bai-doc" / f"hsk{lv}.txt") for lv in range(1, 7)
                if (DATA / "bai-doc" / f"hsk{lv}.txt").exists()}
    for lv, items in readings.items():
        for it in items:
            it["k"] = ""
            for q in it["q"]:
                assert len(set(q[1:])) == len(q) - 1, f"hsk{lv}.txt '{it['t']}': phương án trùng: {q}"
    # Bài dài có câu hỏi (k = "dai") và văn kinh điển đã hết bản quyền (k = "kd")
    for lv, kind, fn in ((5, "dai", "hsk5-dai.txt"), (6, "kd", "kinh-dien.txt")):
        for it in parse_readings(DATA / "bai-doc" / fn):
            it["k"] = kind
            for q in it["q"]:
                assert len(set(q[1:])) == len(q) - 1, f"{fn} '{it['t']}': phương án trùng: {q}"
            readings[lv].append(it)
    for lv, items in readings.items():
        for it in items:
            if len(it["zh"]) != len(it["vi"]):
                print(f"  ! HSK{lv} '{it['t']}': {len(it['zh'])} đoạn Trung / {len(it['vi'])} đoạn Việt")
    print("Bài đọc:", {lv: len(v) for lv, v in readings.items()})
    if check_only:
        return

    lex = load_lexicon() | set(vocab_map)
    cv = load_cv()
    all_tokens = []

    def seg(text):
        toks = segment(text, lex)
        all_tokens.extend(toks)
        return toks

    read_out = []
    for lv, items in readings.items():
        for it in items:
            r = {"l": lv, "t": it["t"], "tv": it["tv"], "tt": seg(it["t"]),
                 "zh": [seg(p) for p in it["zh"]], "vi": it["vi"]}
            if it["k"]:
                r |= {"k": it["k"], "src": it["src"]}
            if it["q"]:
                r["q"] = [[seg(q[0]), q[1:]] for q in it["q"]]
            read_out.append(r)

    # ---- Cấu trúc câu
    grammar = []
    with open(DATA / "cau-truc.tsv", encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            grammar.append([int(r["cap"]), r["nhom"], r["cau_truc"], r["y_nghia"], seg(r["vi_du"]), r["dich"]])
    grammar.sort(key=lambda g: g[0])  # mục bổ sung nối cuối file -> xếp lại theo cấp (giữ thứ tự trong cấp)
    # ---- Luyện dịch câu: [cấp, các từ đã tách, câu tiếng Việt, nguồn g=cấu trúc / r=bài đọc / t=Tatoeba]
    def split_zh(p):
        return [s for s in re.findall(r"[^。！？]+[。！？]+[”」]?", p) if s.strip()]

    def split_vi(p):
        return [s.strip() for s in re.findall(r"[^.!?…]+(?:[.!?…]+[”\"]?|$)", p) if s.strip()]

    trans = [[g[0], g[4], g[5], "g"] for g in grammar]
    for lv, items in readings.items():
        for it in items:
            if it["k"] == "kd":  # văn cổ điển: câu văn chương, không đưa vào luyện dịch
                continue
            for zp, vp in zip(it["zh"], it["vi"]):
                zs, vs = split_zh(zp), split_vi(vp)
                if len(zs) == len(vs):  # chỉ ghép khi số câu hai bên bằng nhau, tránh lệch cặp
                    trans += [[lv, seg(z.strip()), v, "r"] for z, v in zip(zs, vs) if 4 <= len(z) <= 60]
    wl = {}
    for v in vocab:
        if v["l"]:
            wl[v["w"]] = min(wl.get(v["w"], 9), v["l"])
    for z, v in json.loads((DATA / "_gen" / "tatoeba_vie.json").read_text(encoding="utf-8")):
        if z in TATOEBA_SKIP:
            continue
        toks = seg(z)
        known = [wl[t] for t in toks if t in wl]
        trans.append([max(1, min(6, max(known, default=1))), toks, v, "t"])
    # Câu ví dụ Tatoeba có tiếng Anh (D.ex) dùng lại cho chiều dịch Anh ở trình duyệt – build chỉ tính cấp từng câu
    ex_lv = {}
    for k, v in json.loads((DATA / "_gen" / "examples.json").read_text(encoding="utf-8")).items():
        if v[2] and v[0].replace("|", "") not in TATOEBA_SKIP:
            known = [wl[t] for t in v[0].split("|") if t in wl]
            ex_lv[k] = max(1, min(6, max(known, default=1)))
    # ---- Tiếng Trung xưởng: thuật ngữ được thêm vào bộ tách từ (chỉ cho mẫu câu xưởng, không đổi cách tách bài đọc)
    terms, phrases = load_factory(vocab_map, cv)
    lex_x = lex | {t[0] for t in terms}
    phrase_out = []
    for grp, z, v in phrases:
        toks = segment(z, lex_x)
        all_tokens.extend(toks)
        known = [wl[t] for t in toks if t in wl]
        lv = max(1, min(6, max(known, default=1)))
        phrase_out.append([grp, toks, v, lv])
        trans.append([lv, toks, v, "x"])
    print(f"Tiếng Trung xưởng: {len(terms)} thuật ngữ, {len(phrases)} mẫu câu")
    # Bản dịch tiếng Anh tự soạn (data/dich-anh.tsv: zh <tab> en) gắn vào câu cùng chữ -> phần tử thứ 5
    with open(DATA / "dich-anh.tsv", encoding="utf-8") as f:
        en_map = {r["zh"]: r["en"] for r in csv.DictReader(f, delimiter="	", quoting=csv.QUOTE_NONE)}
    used = set()
    for t in trans:
        z = "".join(t[1])
        if len(t) == 4 and z in en_map:
            t.append(en_map[z])
            used.add(z)
    miss = set(en_map) - used
    assert not miss, f"dich-anh.tsv: câu không khớp câu nào: {sorted(miss)[:5]}"
    print("Luyện dịch:", len(trans), "câu –", {s: sum(1 for t in trans if t[3] == s) for s in "grtx"}, "· Tatoeba Anh", len(ex_lv),
          "· có tiếng Anh", sum(1 for t in trans if len(t) > 4))
    sandhi = build_sandhi(vocab, cv)
    # ---- Từ dễ nhầm, thành ngữ, khẩu ngữ, phát âm
    chars0 = json.loads((DATA / "_gen" / "chars.json").read_text(encoding="utf-8"))
    chars_hv = {c["c"]: c["hv"].split(",")[0].strip() for c in chars0 if c["hv"]}
    confus = load_confusables(seg)
    idioms = load_idioms(seg, lex, vocab_map, cv, chars_hv)
    colloq = load_colloquial(seg, lex, vocab_map, cv)
    lessons = load_lessons()
    # Hướng dẫn Viết: HSK5 (viet-huong-dan.txt) + các cấp khác (tiêu đề '## HSKn · …') -> [tiêu đề, khối, cấp]
    write_guide = [l + [5] for l in load_lessons("viet-huong-dan.txt")]
    for l in load_lessons("viet-huong-dan-cap.txt"):
        m = re.match(r"HSK(\d) · (.+)$", l[0])
        assert m, f"viet-huong-dan-cap.txt: tiêu đề thiếu 'HSKn · ': {l[0]}"
        write_guide.append([m.group(2), l[1], int(m.group(1))])
    writing = load_writing(seg)
    # Cấu trúc đề + mẹo làm bài theo cấp (tiêu đề '## HSKn · …', HSK0 = chung) -> [tiêu đề, khối, cấp]
    exam_tips = []
    for l in load_lessons("meo-thi.txt"):
        m = re.match(r"HSK(\d) · (.+)$", l[0])
        assert m, f"meo-thi.txt: tiêu đề thiếu 'HSKn · ': {l[0]}"
        exam_tips.append([m.group(2), l[1], int(m.group(1))])
    print(f"Viết HSK: {len(write_guide)} mục hướng dẫn; đề viết", {k: sum(1 for w in writing if w[0] == k) for k in WRITE_KINDS})
    print(f"Từ dễ nhầm: {len(confus)} nhóm, {sum(len(g[5]) for g in confus)} câu luyện; thành ngữ {len(idioms)}; "
          f"khẩu ngữ {len(colloq)}; phát âm {len(lessons)} bài")
    print("Biến điệu:", len(sandhi), "mục –", {k: sum(1 for s in sandhi if (vocab[s[0]]["w"][s[1]] if vocab[s[0]]["w"][s[1]] in "一不" else "3-3") == k)
                                              for k in ("一", "不", "3-3")})

    syllabus = []
    with open(SYL / "语法.csv", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if r["级别"] in LEVELS:
                syllabus.append([LEVELS[r["级别"]], r["类别名称"] or r["类别"], r["细目"],
                                 re.sub(r"\s+", " ", r["语法内容"])])

    # ---- Bộ thủ
    chars = json.loads((DATA / "_gen" / "chars.json").read_text(encoding="utf-8"))
    bounds = [(1, 6), (7, 29), (30, 60), (61, 94), (95, 117), (118, 146), (147, 166), (167, 175), (176, 186),
              (187, 194), (195, 200), (201, 204), (205, 208), (209, 210), (211, 211), (212, 213), (214, 214)]
    radicals = []
    with open(DATA / "bo-thu-214.tsv", encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            n = int(r["so"])
            strokes = next(i + 1 for i, (a, b) in enumerate(bounds) if a <= n <= b)
            ex = sorted((c for c in chars if c["r"] == n), key=lambda c: (c["l"], c["s"]))
            radicals.append([n, r["bo"], r["bien_the"], r["pinyin"], r["ten"], r["nghia"], strokes,
                             [[c["c"], c["l"], c["hv"].split(",")[0]] for c in ex]])
    assert len(radicals) == 214, len(radicals)

    # ---- Đề chính thức (PDF của CTI, nằm sẵn trong dist/de-thi-chinh-thuc; chỉ trích đáp án)
    # --release: bản phát hành GitHub – không kèm đề chính thức (PDF có bản quyền, đáp án đề scan giữ riêng)
    release = "--release" in sys.argv
    official = [] if release else load_official(DIST / "de-thi-chinh-thuc")
    print(f"Đề chính thức: {len(official)} đề –", ", ".join(f"{o['id']}({sum(len(p['q']) for s in o['s'] for p in s['p'])})"
                                                            for o in official))

    # Câu chữ trong đề cũng tra được sau khi nộp bài
    for e in exams:
        for s in e["s"]:
            for g in s["g"]:
                g["pt"] = seg(g["p"]) if g["p"] else []
                for q in g["q"]:
                    q["qt"] = seg(q["q"])

    words = [[v["w"], v["p"], v["l"], v["t"], v["hv"], v["vi"], v["en"], v.get("lt", ""), v["l21"]] for v in vocab]
    payload = {
        "words": words, "readings": read_out, "grammar": grammar, "syllabus": syllabus, "trans": trans,
        "radicals": radicals, "exams": exams, "official": official,
        "factory": {"terms": terms, "phrases": phrase_out}, "sandhi": sandhi,
        "confus": confus, "idioms": idioms, "colloq": colloq, "lessons": lessons, "wguide": write_guide, "writing": writing, "tips": exam_tips,
        # câu ví dụ Tatoeba theo chỉ số từ (build_examples.py)
        "ex": json.loads((DATA / "_gen" / "examples.json").read_text(encoding="utf-8")),
        "exLv": ex_lv,  # chỉ số từ -> cấp câu ví dụ (câu có tiếng Anh) – nguồn "e" của Dịch câu
        # 3.088 chữ của đại cương: chữ -> [pinyin, nghĩa, cấp chữ (7 = bậc 7–9), Hán Việt]
        "chars": {c["c"]: [c["p"], c["vi"], c["l"], c["hv"]] for c in chars},
        "dict": build_dict(all_tokens, vocab_map, cv),
        "built": datetime.date.today().isoformat(),
    }
    # Thứ tự nét chữ HSK1–3 (build_strokes.py lọc từ hanzi-writer-data / Make Me a Hanzi) + nguyên văn giấy phép Arphic
    sk = DATA / "_gen" / "strokes.json"
    if sk.exists():
        payload["strokes"] = json.loads(sk.read_text(encoding="utf-8"))
        payload["strokesLic"] = (DATA / "net-chu" / "ARPHICPL.TXT").read_text(encoding="utf-8")
        print(f"Thứ tự nét: {len(payload['strokes'])} chữ")
    fill, order = gen_drills(trans, vocab_map, chars, cv)
    payload["wfill"], payload["worder"] = fill, order
    if "--dump-drills" in sys.argv:  # soát tay chất lượng câu sinh ra
        Path(sys.argv[sys.argv.index("--dump-drills") + 1]).write_text(json.dumps([fill, order], ensure_ascii=False), encoding="utf-8")
    print("Luyện viết tự sinh: điền chữ", {l: sum(1 for f in fill if f[0] == l) for l in (1, 2, 3)},
          "· sắp xếp câu", {l: sum(1 for o in order if o[0] == l) for l in range(1, 6)})
    tpl = (HERE / "build" / "template.html").read_text(encoding="utf-8")
    ver = "v1.0." + datetime.date.today().strftime("%y%m%d")
    src_exams = DIST / "de-thi-chinh-thuc"

    def write(out, no_speech, clean=True):
        data = payload
        if no_speech:  # bản không loa: không tham chiếu file âm thanh
            data = {**payload, "official": [{**o, "mp3": ""} for o in official]}
        data_json = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        html = (tpl.replace("@@DATA@@", data_json).replace("@@VERSION@@", ver)
                .replace("/*@@NO_SPEECH@@*/false", "true" if no_speech else "false"))
        out.parent.mkdir(parents=True, exist_ok=True)
        for old in out.parent.glob("HocHSK-*.html") if clean else []:
            old.unlink()
        out.write_text(html, encoding="utf-8")
        print(f"Đã ghi {out} ({out.stat().st_size / 1e6:.2f} MB)")

    if release:  # cả 2 bản chung một thư mục dist/phat-hanh, không đụng dist/ đang dùng
        rel = DIST / "phat-hanh"
        rel.mkdir(parents=True, exist_ok=True)
        for old in rel.glob("HocHSK-*.html"):
            old.unlink()
        write(rel / f"HocHSK-{ver}.html", False, clean=False)
        write(rel / f"HocHSK-KhongLoa-{ver}.html", True, clean=False)
        return
    write(DIST / f"HocHSK-{ver}.html", False)
    # Bản không loa: thư mục riêng, chỉ chép PDF (bỏ ~128 MB mp3)
    kl = DIST / "KhongLoa"
    write(kl / f"HocHSK-KhongLoa-{ver}.html", True)
    for pdf in src_exams.rglob("*.pdf"):
        dst = kl / "de-thi-chinh-thuc" / pdf.relative_to(src_exams)
        if not dst.exists() or dst.stat().st_size != pdf.stat().st_size:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(pdf.read_bytes())
    print(f"dict {len(payload['dict'])} mục")


if __name__ == "__main__":
    main()
