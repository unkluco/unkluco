# Quỹ đạo

[Thành tích](achievements.json) là nguồn dữ liệu chung cho [ảnh máy tính](quy-dao.svg), [ảnh điện thoại](quy-dao-mobile.svg) và danh sách mở rộng trên [hồ sơ](../README.md).

## Cập nhật

1. Sửa `orbit/achievements.json`. Thông tin Codeforces nằm trong `handle`, `rank` và `peak`. Để thêm huy hiệu, sao chép một mục trong `tin`, `ai` hoặc `toan` rồi sửa các trường. Thứ tự trong tệp cũng là thứ tự hiển thị.
2. Từ thư mục gốc của repo, chạy hai lệnh sau với Python 3.10 trở lên. Chỉ cần thư viện chuẩn.

```sh
python orbit/build.py
python orbit/build.py --check
```

3. Mở hai tệp SVG bằng trình duyệt để kiểm tra chữ và chuyển cảnh. Commit tệp JSON, hai SVG và README ở thư mục gốc cùng nhau. Chỉ sửa JSON trên GitHub sẽ chưa cập nhật ảnh.

## Mở đầu và kết thúc

Trong `achievements.json`, sửa `intro` để thay lời chào phía trên tên, `outro` để thay lời cảm ơn và `github` để thay tên tài khoản ở cảnh cuối. Nhập tên tài khoản không kèm dấu `@`.

Hai cảnh dài 3,5 giây mỗi cảnh. Để điều chỉnh, sửa `INTRO_SECONDS` và `OUTRO_SECONDS` ở đầu `build.py`. Nên giữ mỗi cảnh từ 2,5 giây trở lên để có thời gian chuyển động. Hàm `bookends` vẽ hai cảnh và `scene_style` đồng bộ chuyển động của hành tinh với các trang thành tích.

## Thiết kế huy hiệu

| Trường | Nội dung |
| --- | --- |
| `year` | Chuỗi năm thi trên dải băng, ví dụ `"2026"` hoặc `"2022–2023"` |
| `award` | Dòng nổi bật dưới huy hiệu |
| `lines` | 1 đến 4 dòng ngắn, bắt đầu bằng tên cuộc thi. Ưu tiên tối đa 22 ký tự mỗi dòng để dễ đọc trên điện thoại. |
| `icon` | `trophy`, `code`, `balloons`, `bridge`, `city`, `compass`, `temple`, `flag`, `atom`, `chip`, `algebra`, `geometry` |
| `color` | `gold`, `silver`, `bronze`, `lilac`, `azure`, `violet`, `teal`, `cyan`, `aqua`, `platinum` |

Mỗi hạng mục cần ít nhất một huy hiệu. Mỗi trang chứa tối đa 8 huy hiệu. Trang có 1 hoặc 2 huy hiệu dùng kích thước lớn. Trong [build.py](build.py), hàm `pages` chia trang và đặt thời lượng, `glyph` vẽ biểu tượng, `badge` bố trí nội dung và `style` điều khiển chuyển động.

Để thêm nội dung riêng vào README gốc, đặt bên ngoài cặp dấu `<!-- orbit:start -->` và `<!-- orbit:end -->`. Trình tạo chỉ thay phần nằm giữa hai dấu này. Nếu thiết bị bật chế độ giảm chuyển động, ảnh dừng ở trang đầu và người xem vẫn có thể mở danh sách đầy đủ.
