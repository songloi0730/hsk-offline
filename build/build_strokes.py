"""Lọc dữ liệu thứ tự nét (hanzi-writer-data, gốc Make Me a Hanzi – Arphic Public License) cho chữ HSK cơ bản.

Chạy:  python -I build/build_strokes.py <thư mục package đã giải nén của hanzi-writer-data> [cấp chữ tối đa, mặc định 3]
Vào:   <pkg>/<chữ>.json  {"strokes": [path SVG…], "medians": [[[x, y]…]…], "radStrokes": […]}
Ra:    data/_gen/strokes.json  {chữ: [[path…], [[x, y, x, y…]…]]}  (bỏ radStrokes, trung tuyến làm phẳng thành 1 mảng)
       data/net-chu/ARPHICPL.TXT  (giấy phép giữ nguyên văn – điều kiện để được phân phối lại)
"""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from textlib import HERE  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")


def main():
    pkg, max_lv = Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 3
    chars = json.loads((HERE / "data" / "_gen" / "chars.json").read_text(encoding="utf-8"))
    want = [c["c"] for c in chars if c["l"] <= max_lv]
    out, miss = {}, []
    for ch in want:
        f = pkg / f"{ch}.json"
        if not f.exists():
            miss.append(ch)
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        out[ch] = [d["strokes"], [[v for pt in m for v in pt] for m in d["medians"]]]
    dst = HERE / "data" / "_gen" / "strokes.json"
    dst.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (HERE / "data" / "net-chu").mkdir(exist_ok=True)
    shutil.copyfile(pkg / "ARPHICPL.TXT", HERE / "data" / "net-chu" / "ARPHICPL.TXT")
    print(f"{len(out)} chữ (HSK1–{max_lv}), thiếu {len(miss)}: {''.join(miss)} -> {dst} ({dst.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
