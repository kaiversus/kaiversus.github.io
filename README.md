# kaiversus.github.io

## Chú thích thuật ngữ (hover tooltip)

Hover (máy tính), tab tới, hoặc chạm (điện thoại) vào thuật ngữ có gạch chân chấm để hiện giải thích ngắn phía trên chữ. Nếu phía trên không đủ chỗ, tooltip tự lật xuống dưới. Bấm `Esc` để đóng.

Từ điển dùng chung nằm ở [`_data/glossary.yml`](_data/glossary.yml). Có 4 cách dùng trong bài viết:

| Cách | Viết trong Markdown | Ghi chú |
| --- | --- | --- |
| Giải thích ngay tại chỗ | `[[Hooking::Kỹ thuật chặn lời gọi hàm]]` | Dùng `::`, không dùng dấu gạch đứng (kramdown hiểu nhầm thành bảng) |
| Lấy từ từ điển | `[[IAT]]`, `<abbr>DLL</abbr>`, `<abbr data-term="rva">địa chỉ RVA</abbr>` | Tra không phân biệt hoa thường, hỗ trợ `aliases` |
| Abbreviation của kramdown | thêm một dòng `*[PE]: Portable Executable` ở bất kỳ đâu trong bài | Tự gắn vào **mọi** chữ `PE` trong bài |
| Tự động | front matter `glossary: true` | Gắn vào **lần xuất hiện đầu tiên** của mỗi thuật ngữ trong từ điển (khớp đúng hoa/thường, bỏ qua code, link, tiêu đề) |

Không gắn vào: code block, inline code, link, tiêu đề. Nếu `[[X]]` không có trong từ điển, chữ vẫn hiện bình thường và console in cảnh báo.
