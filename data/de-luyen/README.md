# Định dạng đề luyện (tự soạn)

Mỗi file `hsk{N}-{a,b}.txt` chứa nhiều đề. Cú pháp từng dòng:

| Tiền tố | Ý nghĩa |
|---|---|
| `### Tên đề` | Bắt đầu một đề mới |
| `S: Tên phần` | Bắt đầu phần (dạng bài) trong đề |
| `P: đoạn văn` | Đoạn văn dùng chung cho các câu `Q:` phía sau (đến khi gặp `P:`/`S:` mới) |
| `Q: đề bài \| A \| B \| C [\| D] => X // giải thích` | Câu hỏi, các lựa chọn cách nhau bởi ` \| `, `X` là chữ cái đáp án, sau `//` là giải thích tiếng Việt |

Chỗ trống trong câu viết `（ ）`. Đoạn văn điền chỗ trống HSK5 đánh số `(1)`, `(2)`…
Kiểm tra cấu trúc: `python -I build/build.py --check`.
