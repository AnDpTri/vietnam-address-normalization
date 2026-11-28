# Dữ liệu huấn luyện bộ chấm hành chính

Năm bộ lấy từ các nhãn của địa chỉ đích trong `data/du_lieu_khoi_phuc/kfold/phat_trien`. Mỗi địa chỉ gốc góp đủ 21 phiên bản, gồm ca sạch `00` và các ca `01–20`. Ở hai ca phủ định, giữ các đoạn có vai trò `dia_chi_dich`.

| Thư mục | Bộ chấm | Fold 1 | Fold 2 | Fold 3 | Test | Tổng |
|---|---|---:|---:|---:|---:|---:|
| `cu/tinh` | Tỉnh trước sáp nhập | 63.147 | 63.189 | 63.273 | 21.126 | 210.735 |
| `cu/huyen` | Huyện trước sáp nhập | 63.147 | 63.189 | 63.273 | 21.126 | 210.735 |
| `cu/xa` | Xã trước sáp nhập | 63.147 | 63.189 | 63.273 | 21.126 | 210.735 |
| `moi/tinh` | Tỉnh sau sáp nhập | 21.000 | 20.937 | 20.874 | 6.930 | 69.741 |
| `moi/xa` | Xã sau sáp nhập | 21.000 | 20.937 | 20.874 | 6.930 | 69.741 |
| **Tổng** | | **231.441** | **231.441** | **231.567** | **77.238** | **771.687** |

Mỗi thư mục có ba tệp `fold_1.jsonl.gz`, `fold_2.jsonl.gz`, `fold_3.jsonl.gz` và một tệp `test.jsonl.gz`. Mỗi lượt kiểm chứng chéo học trên hai fold và dùng fold thứ ba để kiểm chứng. Tệp test dùng để kiểm tra nội bộ bộ phát triển. [Thống kê theo ca, kích thước và SHA-256 của từng tệp](THONG_KE.json)

## Đọc một mẫu

Tệp là JSONL UTF-8 nén gzip. Ví dụ cấp huyện trong cây cũ:

```json
{"id":"A-cu-00001-00","ma_ca":"00","tap":"fold_1","moc":"cu","cap_hanh_chinh":"huyen","text":"quận Ba Đình","ma_cha":"01","ma":"001","trang_thai_nguon":"xac_dinh"}
```

- `text` là nguyên văn đoạn nhãn. `ma` là đáp án. Giữ các mã dưới dạng chuỗi để giữ số 0 ở đầu.
- `moc` chọn cây và `cap_hanh_chinh` chọn bộ chấm. Lấy toàn bộ con trực tiếp của `ma_cha` từ danh mục của cây đó. Khi `ma_cha` là `null`, dùng các đơn vị cấp tỉnh trong cây. Cha của xã cũ là huyện. Cha của xã mới là tỉnh.
- `id`, `ma_ca` và `tap` truy về dòng gốc. `trang_thai_nguon` ghi trạng thái xác định hoặc mơ hồ của cả địa chỉ trong bộ phát triển.

## Phạm vi đánh giá

Cách chia bộ phát triển giữ địa chỉ gốc và nhóm liên kết cũ–mới cùng phân vùng. Khi tách riêng từng trường, các đoạn giống nhau từ những địa chỉ khác nhau vẫn được giữ. Trong tập test, nếu đếm theo tổ hợp duy nhất `(ma_cha, text, ma)`, có 449/449 tổ hợp tỉnh cũ, 2.067/2.158 tổ hợp huyện cũ và 254/255 tổ hợp tỉnh mới đã xuất hiện trong ba fold. Tỷ lệ đúng trên cách chia này đo hiệu quả trên các địa chỉ giữ riêng của bộ phát triển. Để đo khả năng nhận diện cách viết chưa gặp ở từng cấp, cần chấm riêng các tổ hợp chưa từng xuất hiện trong dữ liệu học.

Kiểm tra cả năm bộ cũng tìm thấy 172 đầu vào cấp xã cũ và 41 đầu vào cấp xã mới có từ hai mã đáp án trở lên cho cùng cặp `(ma_cha, text)`. Giữ nguyên các dòng và mã tham chiếu để có đủ 21 phiên bản. Bộ chấm chỉ nhìn thấy cùng một đầu vào ở các dòng đó.

## Trích lại dữ liệu

Dùng Python 3.11 trở lên. Chạy từ thư mục gốc dự án và chọn một thư mục đầu ra mới.

```powershell
python -B -X utf8 -m scripts.du_lieu.tao_du_lieu_cham_hanh_chinh --out data/du_lieu_khoi_phuc/admin_scoring_rebuilt
```
