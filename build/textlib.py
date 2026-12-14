"""Tiện ích dùng chung: nạp từ điển, tách từ (FMM), tra mức HSK của từ."""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
DICT_SRC = HERE.parent / "tu-dien-offline" / "_src"  # dự án tu-dien-offline đặt cạnh dự án này
HAN = re.compile(r"[\u4e00-\u9fff]")


def load_vocab():
    return json.loads((HERE / "data" / "_gen" / "vocab.json").read_text(encoding="utf-8"))


def word_levels(vocab):
    lv = {}
    for v in vocab:  # theo đại cương 2025; l = 0 (chỉ có trong chuẩn 2021) coi như ngoài đại cương
        lv[v["w"]] = min(lv.get(v["w"], 9), v["l"] or 9)
    return lv


def load_lexicon():
    """Tập từ (giản thể) của CEDICT + CVDICT để tách từ."""
    words = set()
    for fn in ("cedict_ts.u8", "CVDICT.u8"):
        with open(DICT_SRC / fn, encoding="utf-8") as f:
            for line in f:
                if not line.startswith("#"):
                    parts = line.split(" ", 2)
                    if len(parts) > 1:
                        words.add(parts[1])
    return words


def segment(text, lexicon, maxlen=6):
    """Forward maximum matching; ký tự không phải chữ Hán giữ nguyên thành 1 token."""
    out, i = [], 0
    while i < len(text):
        if not HAN.match(text[i]):
            j = i
            while j < len(text) and not HAN.match(text[j]):
                j += 1
            out.append(text[i:j])
            i = j
            continue
        for n in range(min(maxlen, len(text) - i), 0, -1):
            w = text[i:i + n]
            if n == 1 or w in lexicon:
                out.append(w)
                i += n
                break
    return out


def _parse(path):
    items, cur, part = [], None, None
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.startswith("@@"):
            zh_t, _, vi_t = [s.strip() for s in line[2:].partition("|")]
            cur = {"t": zh_t, "tv": vi_t, "zh": [], "vi": [], "before_last": False, "q": [], "src": ""}
            items.append(cur)
            part = "zh"
        elif line.strip() == "#truoc-cuoi" and cur is not None:
            cur["before_last"] = True
        elif line.startswith("#nguon ") and cur is not None:
            cur["src"] = line[7:].strip()
        elif line.startswith("?? ") and cur is not None:
            # câu hỏi đọc hiểu: '?? câu hỏi | đáp án đúng | sai | sai | sai'
            q = [s.strip() for s in line[3:].split("|")]
            if len(q) < 3:
                raise SystemExit(f"{path}: câu hỏi thiếu phương án: {line}")
            cur["q"].append(q)
        elif line.strip() == "==":
            part = "vi"
        elif line.strip() and cur is not None:
            cur[part].append(line.strip())
    return items


def parse_readings(path):
    """File bài đọc: '@@ 标题 | Tiêu đề' rồi các đoạn Trung, '==' rồi các đoạn Việt.
    File '<tên>-them.txt' cạnh đó (nếu có) bổ sung đoạn cho bài cùng tiêu đề: nối vào cuối,
    hoặc chèn trước đoạn kết nếu có dòng '#truoc-cuoi'."""
    items = _parse(path)
    # Câu hỏi đọc hiểu cho bài có sẵn: '<tên>-hoi.txt' gồm '@@ 标题 |' + các dòng '?? ', ghép theo tiêu đề
    hoi = Path(path).with_name(Path(path).stem + "-hoi.txt")
    if hoi.exists():
        by_title = {it["t"]: it for it in items}
        for add in _parse(hoi):
            if add["t"] not in by_title:
                raise SystemExit(f"{hoi}: không tìm thấy bài '{add['t']}'")
            by_title[add["t"]]["q"] += add["q"]
    extra = Path(path).with_name(Path(path).stem + "-them.txt")
    if extra.exists():
        by_title = {it["t"]: it for it in items}
        for add in _parse(extra):
            it = by_title.get(add["t"])
            if it is None:
                raise SystemExit(f"{extra}: không tìm thấy bài '{add['t']}'")
            if len(add["zh"]) != len(add["vi"]):
                raise SystemExit(f"{extra}: '{add['t']}' lệch số đoạn Trung/Việt")
            for key in ("zh", "vi"):
                if add["before_last"]:
                    it[key][-1:-1] = add[key]
                else:
                    it[key] += add[key]
    return items
