# Học HSK 1–6 offline

Một file HTML duy nhất để học tiếng Trung khi **không có internet** (xưởng, máy tính công ty). Mở bằng Chrome/Edge là dùng được.

**Tải về:** mục [Releases](https://github.com/songloi0730/hsk-offline/releases) có sẵn 2 file HTML (bản có loa và bản không loa, ~10 MB mỗi file). Bản phát hành **không kèm đề PDF chính thức** (có bản quyền): tab Đề chính thức chỉ có cấu trúc đề và mẹo làm bài; đề mẫu tải miễn phí ở chinesetest.cn.

**Hai bản trong `dist/`** (khi tự build, có kèm đề):

| Bản | Chép thư mục | Dung lượng | Dùng khi |
|---|---|---|---|
| **Không loa** (khuyên dùng ở xưởng) | `dist/KhongLoa/` | ~126 MB | Máy không có loa / không được phát âm thanh. Tắt hẳn phát âm, không có file nghe; phần nghe của đề làm bằng cách đọc lời thoại in trong PDF (đề nào có) |
| Có loa | `dist/` (file `HocHSK-v….html` + `de-thi-chinh-thuc/`) | ~250 MB | Máy có loa: nút 🔊, chế độ nghe → gõ, file nghe đề HSK 3.0; nút 🔊/🔇 trên thanh tiêu đề tắt hẳn phát âm khi cần |

> **Repo này** chỉ chứa mã build và nội dung tự soạn. `dist/` (file HTML + đề PDF/MP3 có bản quyền) không đưa lên: tự build theo mục bên dưới, đề chính thức tự tải từ các nguồn trong bảng *Nguồn đề* (đặt vào `dist/de-thi-chinh-thuc/<nhóm>/`). Thiếu nhóm đề nào thì build bỏ qua nhóm đó.

## Có gì bên trong

| Phần | Nội dung |
|---|---|
| Từ vựng | Đủ cả bậc 7–9. Chọn được 2 bảng: **Đại cương thi 2025** 《HSK考试大纲》 (300/200/500/1000/1600/1800 + 5.600 bậc 7–9 = 11.000 – đã đối chiếu từng mục với PDF đại cương 406 trang) và **Tiêu chuẩn 2021** GF0025-2021 (500/772/973/1000/1071/1140 + 5.636 = 11.092). Tổng 12.316 mục. Pinyin, âm Hán Việt, nghĩa Việt/Anh, từ loại, lượng từ |
| Tra chữ | Bấm vào bất kỳ chữ/từ nào: hiện cấp từ, cấp 2021 và cấp chữ trong bảng 3.088 chữ của đại cương, kèm pinyin, Hán Việt, nghĩa |
| Thẻ ghi nhớ | Trộn ngẫu nhiên, chọn số thẻ/lượt (10…500 hoặc tất cả), "Nhớ / Chưa nhớ" (hộp Leitner); chế độ **tự động** lật sau 1–8 s và chuyển thẻ sau 1–8 s (P = tạm dừng); câu ví dụ ở mặt sau (tuỳ chọn có/không pinyin). Thẻ khung cao cố định (360px, màn hẹp 420px – đo trên toàn bộ 11.000 từ) nên lật không làm thẻ nhảy kích thước; mặt sau thay mặt trước, chữ Hán chỉ hiện một lần |
| Câu ví dụ | 7.267 từ có câu ví dụ Tatoeba (gần đủ HSK1–3, ~92% HSK4, ~84% HSK5, ~65% HSK6): pinyin, bản dịch Anh (một số có tiếng Việt), bấm từ trong câu để tra; hiện cả trong danh sách Từ vựng |
| Kiểm tra gõ chữ | Nhìn chữ Trung → gõ lại chữ Trung; nghĩa(+pinyin) → gõ chữ; chữ → gõ pinyin; chọn nghĩa; (bản có loa) nghe → gõ. **Chọn lượng từ** (一＿汉语: 468 danh từ HSK1–6 có lượng từ riêng theo CC-CEDICT; phương án nhiễu loại các lượng từ từng đi chung với đáp án và các nhóm hay thay nhau như 杯/碗/盘, 只/条/头). **Biến điệu** (295 từ: 一 đọc yī/yí/yì, 不 đọc bù/bú/bu nhẹ – đáp án theo pinyin đại cương, bỏ các mục ghi lệch quy tắc như 一会儿 yīhuìr; hai thanh 3 liền nhau – 162 từ 2 chữ theo CC-CEDICT). Hai chế độ này không tính vào Ôn tập |
| Dịch câu | Gõ bản dịch Trung → Việt / Việt → Trung (~2.960 câu: 237 câu cấu trúc + 2.173 câu tách từ bài đọc HSK1–6 + 89 mẫu câu xưởng (bật sẵn) + 461 câu Tatoeba có tiếng Việt (tắt sẵn – bản dịch cộng đồng)), hoặc **Trung → Anh / Anh → Trung**: 326 câu cấu trúc + xưởng có bản dịch Anh tự soạn (`data/dich-anh.tsv`, khớp theo câu Trung, build báo lỗi nếu câu không khớp) + 7.188 câu ví dụ Tatoeba có tiếng Anh (dùng lại `D.ex`, cấp tính sẵn ở `D.exLv`); bài đọc chưa có tiếng Anh. Nguồn chỉ hiện khi có câu cho ngôn ngữ đang chọn. Hai cách chấm: **so khớp tự động** (độ khớp % theo dãy con chung dài nhất – chữ Hán với tiếng Trung, từ với tiếng Việt, tuỳ chọn bỏ dấu; tô xanh/gạch/đỏ) hoặc **xem đáp án rồi tự đánh giá**; cả hai đều cho tự sửa Đúng/Chưa đúng vì dịch đúng ý không nhất thiết đúng từng chữ |
| Ôn tập | **Ôn theo lịch (lặp lại ngắt quãng)**: mỗi lần trả lời đúng ở Thẻ/Kiểm tra/Ôn tập, từ lên một hộp và hẹn ôn lại sau 1 → 3 → 7 → 14 → 30 ngày; sai thì về hộp đầu, hẹn ngày mai. Trang chủ và tab Ôn tập hiện số từ đến hạn hôm nay. Tiến độ cũ (chưa có lịch) được tính đến hạn từ ngày mở bản mới. Ngoài ra vẫn gom từ làm sai/chưa nhớ/đánh dấu ☆ |
| Phát âm & pinyin | 7 bài tự soạn cho người Việt: cấu tạo âm tiết, 4 thanh + thanh nhẹ (so với dấu tiếng Việt), 21 thanh mẫu (bật hơi, 3 nhóm j/q/x – zh/ch/sh – z/c/s), vận mẫu (-n/-ng, ü, i sau z/c/s/zh…), quy tắc viết pinyin (y/w, bỏ ¨, iu/ui/un, đặt dấu, dấu '), biến điệu – thanh nhẹ – 儿化, bảng lỗi người Việt hay mắc. **Kiểm tra viết pinyin**: 588 câu tự sinh từ bảng 3.088 chữ (cho thanh mẫu + vận mẫu gốc + thanh → chọn cách viết đúng; phương án sai = quên rút gọn/đổi y,w/bỏ ¨, đặt dấu sai chỗ, sai thanh) |
| Từ dễ nhầm | 42 nhóm tự soạn (31 nhóm gần nghĩa: 二/两, 不/没, 会/能/可以, 再/又/还, 的/地/得, 以后/后来, 就/才, 了/过, 适合/合适…; 11 nhóm dễ viết nhầm: 在/再, 带/戴, 坐/座, 买/卖, 已/己, 未/末…) có giải thích + ví dụ; 103 câu luyện chọn từ, mỗi câu chỉ một đáp án đúng (đã soát loại các câu mà phương án "sai" vẫn nói được) |
| Thành ngữ & khẩu ngữ | 104 thành ngữ 4 chữ (21 có trong đại cương HSK1–6, còn lại chủ yếu bậc 7–9): pinyin, âm Hán Việt (cột `hv` sửa tay chữ nhiều âm như 塞 tái), nghĩa, câu tương đương tiếng Việt, ví dụ; kiểm tra chọn nghĩa / điền thành ngữ vào câu. 75 câu khẩu ngữ hằng ngày (đáp lời, đồng ý – từ chối, cảm xúc, tiếng lóng 放鸽子/炒鱿鱼…) kèm cách hiểu sát chữ dễ nhầm – cách hiểu này được dùng làm phương án nhiễu khi kiểm tra |
| 214 bộ thủ | Tên Hán Việt, pinyin, nghĩa, biến thể, số nét + chữ HSK thuộc mỗi bộ; có kiểm tra |
| Cấu trúc câu | 237 cấu trúc hay dùng (thêm 50 mục HSK1–3 còn thiếu so với đại cương: động từ năng nguyện, giờ/ngày/tiền, lượng từ, giới từ 从/离/往/给/跟, 是……的, 让/叫/请, 才/就, 又/再…; build xếp lại theo cấp) + danh mục 459 điểm ngữ pháp HSK 1–6 của đại cương |
| Tiếng Trung xưởng | 89 mẫu câu tự soạn theo tình huống (chào hỏi, nhờ giúp, giao ca, vận hành máy, báo lỗi, chất lượng, bảo trì, an toàn, kho, họp, đọc số & đơn vị) – bật pinyin, che nghĩa để tự dịch, bấm từ để tra; cũng là nguồn "Tiếng Trung xưởng" trong Dịch câu. 1.251 thuật ngữ máy/xưởng theo 30 nhóm (dùng chung `../tu-dien-offline/data/thuat-ngu-*.tsv`), tìm bằng chữ/pinyin/nghĩa Việt/Anh, kiểm tra chọn nghĩa hoặc gõ chữ; bấm từ trong bất kỳ câu nào cũng tra được thuật ngữ này |
| Bài đọc | 12 bài HSK1 + 16 bài HSK2 (chỉ dùng từ của cấp, 65–110 chữ) + 35 bài × HSK 3, 4, 5 + 30 bài HSK6 (tự soạn; ~250–290 / ~330–380 / ~450–550 / ~570–800 chữ); bài HSK1–4 mỗi bài 3 câu hỏi đọc hiểu (`hsk{N}-hoi.txt` cho HSK3–4), bấm từ tra nghĩa, pinyin, bản dịch, bấm giờ đọc (chữ/phút). Thêm 12 **bài dài HSK5** (550–800 chữ Hán, như bài khóa giáo trình) mỗi bài 4 câu hỏi đọc hiểu, và nhóm **Văn kinh điển**: 落花生, 匆匆, 背影 (tác giả mất 1941/1948 – phạm vi công cộng, văn bản Wikisource, chính tả cũ đổi sang hiện đại, bản dịch tự dịch) |
| Viết HSK | Chọn cấp HSK1–6. Thứ tự nét chữ (HSK1–5, 1.527 chữ – chỉ xem hoạt hình từng nét, bước tới/lui, không chấm chữ viết tay; ô tra từ ở mọi tab có nút ✍ Thứ tự nét). Hướng dẫn từng cấp theo đề mẫu 3.0 (HSK2: chọn bộ phận chữ + viết chữ theo pinyin; HSK3: viết chữ + đặt câu với từ; HSK4: đặt câu nhìn tranh + đoạn ≥80 chữ; HSK6: văn bản ứng dụng ≥150 + bài nghị luận ≥300) và dạng 2.0. Luyện tự sinh: bộ thủ của chữ bị che (HSK1–2), điền chữ theo pinyin với chữ đồng âm/cùng bộ (HSK1–3), sắp xếp câu có nút "câu tôi cũng đúng" (HSK1–5), đặt câu với từ của cấp + soát hình thức + câu mẫu (HSK3–5). 6 đề đoạn văn HSK4 và 6 đề HSK6 có bài mẫu. HSK5: hướng dẫn theo đề mẫu 3.0 (câu 71 nhìn 4 tranh ≥100 chữ, câu 72 viết theo chủ đề ≥200 chữ, 40 phút) và dạng 2.0 cũ; chấm theo hướng nào, khung bài, từ nối, quy tắc ô 稿纸, chữ đồng âm khi thi máy, lỗi người Việt hay mắc. 18 đề luyện (6 tranh tả bằng lời, 8 chủ đề, 4 dạng 5 từ) có bài mẫu tự soạn + dịch + điểm đáng học; ô viết lưu theo người học, đếm chữ, bấm giờ, tự soát (thiếu chữ, thiếu tên nhân vật, thiếu từ bắt buộc, dấu câu kiểu Tây, câu quá dài, số từ nối) |
| Đề luyện đọc | 60 đề ngắn tự soạn (HSK3–5) + 6 đề HSK4 của Mandarin Zone (Đọc + Viết, 295 câu) |
| Đề chính thức | Mục gập "Cấu trúc đề & mẹo làm bài" theo cấp (`data/meo-thi.txt`, bảng phần/câu/dạng lấy từ đề mẫu HSK 3.0, không ghi điểm đạt). 90 đề PDF (15 đề mỗi cấp 1–6) + phiếu trả lời tự chấm: đề mẫu HSK 3.0 (CTI 2025, có MP3), 12 đề thi thử HSK 3.0 bản scan (2 đề/cấp, tải riêng – không kèm repo), đề luyện H?1001–H?1005 (Hanban; bản của LSE, Sishu, Mandarin Mania), đề thi thật 2013 H?1327–H?1332 (Mandarin Mania), đề mẫu HSK 2.0 bộ 1 và bộ 2 (CTI) |
| Người học | Tạo/chọn tên (không mật khẩu), tiến độ riêng; mỗi lần mở file bắt đầu ở "Khách". **Sao lưu / khôi phục** tiến độ ra file `.json` (Trang chủ) để chuyển máy hoặc phòng khi trình duyệt bị xoá dữ liệu – file ghi theo chữ + pinyin của từ nên bản build sau thêm/bớt từ vẫn khôi phục đúng |

## Build lại

```
python -I build/build_vocab.py   # ghép từ vựng 2 chuẩn (cần _src/ và từ điển của dự án tu-dien-offline)
python -I build/build_strokes.py <thư mục package hanzi-writer-data> 5 # lọc nét chữ HSK1–5 -> data/_gen/strokes.json + chép giấy phép data/net-chu/ARPHICPL.TXT (Arphic Public License – phải giữ nguyên văn, ghi rõ đã sửa gì; trang hiện cả hai)
python -I build/build_examples.py # chọn câu ví dụ cho từng từ từ _src/tatoeba (CC BY 2.0 FR) + xuất cặp câu Trung–Việt cho Dịch câu
python -I build/build.py --check # kiểm tra cú pháp/đáp án đề luyện
python -I build/build.py         # ghi dist/ (bản có loa) và dist/KhongLoa/ (bản không loa, chỉ chép PDF)
python -I build/build.py --release # bản phát hành GitHub: 2 file trong dist/phat-hanh/, không kèm đề chính thức
python -I build/check_level.py data/bai-doc/hsk4.txt 4   # dò từ vượt mức trong bài đọc
```

Nguồn trong `_src/` (không đưa lên git):
- `hsk/` – https://github.com/ofou/hsk (MIT), bản sao CSV hệ thống tra cứu đại cương 2025
- `std2021/ivankra/` – https://github.com/ivankra/hsk30 (MIT), danh sách Tiêu chuẩn 2021
- `unihan/` – Unicode Unihan (bộ thủ, số nét)
- `tatoeba/` – downloads.tatoeba.org/exports/per_language: `cmn/eng/vie_sentences.tsv.bz2`, `cmn/cmn-eng_links`, `cmn/cmn-vie_links` (CC BY 2.0 FR)
- Từ điển CVDICT, CC-CEDICT, hanviet-pinyin-wordlist dùng chung với `../tu-dien-offline/_src/`

`dist/de-thi-chinh-thuc/` là nơi lưu đề chính thức (build không tạo lại; chỉ trích đáp án bằng `pdftotext`). Nhóm đề khai báo trong `OFFICIAL_GROUPS` của `build/build.py`.

Đề bản scan không có lớp chữ: đáp án gõ tay trong file riêng `data/dap-an-moni.txt` (không kèm repo; dòng `#nhom <thư mục> | <tên nhóm> | <ghi chú>` khai báo nhóm đề, khối `### <thư mục>/<tên đề>` chứa đáp án). Không có file này thì build bỏ qua nhóm đó.

Sửa nội dung: `data/bai-doc/*.txt` (phần kéo dài ở `hsk{N}-them.txt`), `data/de-luyen/*.txt` (cú pháp: `data/de-luyen/README.md`), `data/cau-truc.tsv`, `data/bo-thu-214.tsv`, `data/mau-cau-xuong.tsv` (nhóm / câu Trung / câu Việt), `data/de-nham.txt` (cú pháp ghi ở đầu file), `data/thanh-ngu.tsv`, `data/khau-ngu.tsv`, `data/phat-am.txt`, `data/bai-doc/hsk5-dai.txt` + `kinh-dien.txt` (thêm `#nguon …` và câu hỏi `?? câu | đúng | sai | sai | sai`), `data/bai-doc/hsk1.txt`, `hsk2.txt` và `hsk3-hoi.txt`, `hsk4-hoi.txt` (câu hỏi ghép theo tiêu đề bài), `data/viet-huong-dan.txt` (HSK5) + `viet-huong-dan-cap.txt` (tiêu đề `## HSKn · …`; cùng cú pháp với phat-am), `data/de-viet.txt` (cú pháp ở đầu file; dạng doan80/ungdung/chude6 cho HSK4/6). Bài luyện Viết tự sinh trong `gen_drills()` của build.py, soát bằng `python -I build/build.py --dump-drills <file.json>`, `data/mandarin-zone/` (xem `NGUON.txt`). Thuật ngữ xưởng sửa ở dự án `tu-dien-offline` (`data/thuat-ngu-*.tsv`), build lại là có.

## Nguồn đề đã xem và quyết định

| Nguồn | Dùng? | Lý do |
|---|---|---|
| chinesetest.cn – gói `HSK3.0.zip`, đề mẫu 2.0 (2 bộ) | ✅ PDF | Tài liệu CTI phát miễn phí |
| Viện Khổng Tử LSE (lse.ac.uk/cibl), Sishu Mandarin | ✅ PDF | Bộ đề luyện H?1001–H?1005 Hanban phát hành |
| github Make-dream-clear/hsk4-mock-exam | ✅ 6 đề tự soạn (CC BY-NC-SA 4.0) | Bỏ 13 đề chép/dựa trên đề chính thức (repo không có quyền cấp phép lại) |
| github sowbug/hsk-mock-exams-pinyin | ⛔ trùng | Các đề H1/H2 đã có |
| Mandarin Mania – đề thi thật 2013 (H?13xx), H5/H6 100x | ✅ PDF | Đề đã công bố; theo quyết định của chủ dự án: dùng tự ôn, phi thương mại |
| chinaeducenter – zip đề 2013 | ⛔ trùng | Cùng các kỳ thi 2013 đã có bản PDF |
| my-hsk, foxhsk, hskbase, chineseshelf, pandachinese, cultureyard | ⛔ | Đề trực tuyến thương mại / không có file tải; chỉ dùng khi có mạng |
| shutcm.edu.cn | ⛔ | Link file hỏng (404) |

## Giấy phép

- **Mã nguồn** (`build/`): MIT — xem `LICENSE`.
- **Nội dung tự soạn** (`data/`: bài đọc, câu hỏi, cấu trúc câu, đề luyện, đề và bài mẫu phần Viết, mẫu câu xưởng, từ dễ nhầm, thành ngữ, khẩu ngữ, phát âm, mẹo thi, bản dịch Anh): CC BY-SA 4.0.
- **Ngoại lệ** giữ giấy phép gốc: `data/mandarin-zone/` – CC BY-NC-SA 4.0 (xem `NGUON.txt`); `data/bai-doc/kinh-dien.txt` – tác phẩm đã hết bản quyền (Wikisource); dữ liệu nét chữ (Make Me a Hanzi / hanzi-writer-data, tải riêng bằng `build/build_strokes.py`) – Arphic Public License, văn bản ở `data/net-chu/ARPHICPL.TXT`.
- **File HTML build ra** gộp thêm dữ liệu của các nguồn trong `_src/` (đại cương HSK – MIT, CVDICT/CC-CEDICT – CC BY-SA 4.0, Tatoeba – CC BY 2.0 FR, Unihan) nên khi chia sẻ phải theo giấy phép của chúng; vì có đề Mandarin Zone, file HTML chỉ được chia sẻ phi thương mại.

## Lưu ý
- Bài đọc, cấu trúc câu, đề luyện ngắn, đề và bài mẫu phần Viết là **tự soạn**, không phải đề thi thật. Không chép bài khóa từ giáo trình (có bản quyền); văn kinh điển chỉ lấy tác phẩm đã hết bản quyền.
- Nghĩa tiếng Việt lấy từ từ điển chung (CVDICT), có thể chưa sát ngữ cảnh. Giải thích đề Mandarin Zone bằng tiếng Anh.
- Pinyin trong bài đọc ghép tự động; chữ đa âm đôi khi sai.
- Đề PDF thuộc bản quyền CTI/Hanban nên không có trong repo. Đề Mandarin Zone (`data/mandarin-zone/`) theo CC BY-NC-SA 4.0: chia sẻ lại phải ghi nguồn, phi thương mại, giữ cùng giấy phép.
