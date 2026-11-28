# Dữ liệu phát triển và kiểm thử chính thức

Hai bộ cùng phủ 13.356 mã cấp xã, gồm 10.035 mã cũ và 3.321 mã mới. Mỗi gốc có 21 ca. Phần hành chính và quan hệ địa bàn lấy từ hai danh mục và các bảng chuyển đổi của dự án. Số nhà, đường, hẻm, tên khu dân cư và các chi tiết dưới xã là dữ liệu giả lập.

| Tệp | Số mẫu | Số gốc | Mẫu mơ hồ |
|---|---:|---:|---:|
| [Phát triển, train](bo_du_lieu/phat_trien/train.jsonl.gz) | 223.041 | 10.621 | 299 |
| [Phát triển, validation](bo_du_lieu/phat_trien/dev.jsonl.gz) | 30.198 | 1.438 | 71 |
| [Phát triển, kiểm tra nội bộ](bo_du_lieu/phat_trien/test.jsonl.gz) | 27.237 | 1.297 | 42 |
| [Kiểm thử chính thức](bo_du_lieu/kiem_thu_chinh_thuc/danh_gia.jsonl.gz) | 280.476 | 13.356 | 448 |
| **Tổng hai bộ** | **560.952** | **13.356 mỗi bộ** | **860** |

**Bộ phát triển** dùng để huấn luyện và đánh giá nội bộ. Phiên bản [3-fold](kfold/phat_trien/) có ba fold và một tệp `test.jsonl.gz` dành cho kiểm tra nội bộ. Mọi ca của một gốc và các mã cũ–mới có liên kết địa bàn cùng phân vùng.

**Bộ kiểm thử chính thức** dùng để chấm từng bước và chấm end-to-end sau khi chốt mô hình và luật tra. Hai bộ dùng chung danh mục địa danh hành chính. Mỗi bộ dùng chi tiết giả lập và kho khuôn riêng, cùng phân bố bố cục và mức khó.

## Hai bộ kiểm thử theo bước

Hai tệp dưới đây lấy từ cùng 280.476 câu, cùng thứ tự và cùng `id` trong [bản gốc dùng cho end-to-end](bo_du_lieu/kiem_thu_chinh_thuc/danh_gia.jsonl.gz). Mỗi tệp có đủ 21 ca của 13.356 địa chỉ gốc.

| Tệp | Cách sử dụng |
|---|---|
| [Gán nhãn](bo_du_lieu/kiem_thu_chinh_thuc/theo_buoc/gan_nhan.jsonl.gz) | Đưa `cau_dau_vao` vào mô hình. Chấm vị trí và loại nhãn theo `nhan`. Mỗi đoạn có `start`, `end`, `label`, `text`. Cả đoạn đích và đoạn bị phủ định đều được gán nhãn theo loại. |
| [Đánh giá sau gán nhãn](bo_du_lieu/kiem_thu_chinh_thuc/theo_buoc/danh_gia_sau_gan_nhan.jsonl.gz) | Chấm chọn đoạn đích, năm bộ chấm hành chính, Beam Search và chi tiết dưới xã. `nhan` giữ cả vai trò, mã, cấp và mốc hành chính từ bản gốc. `chi_tiet_duoi_xa_chuan` lấy từ ca sạch 00 của cùng `id_goc`, có cả ở những câu mơ hồ. |

Khi chấm bộ chọn đích riêng, truyền cả câu và bốn trường của từng đoạn nhãn. So đoạn giữ lại với nhãn có `vai_tro` là `dia_chi_dich` hoặc bỏ trống vai trò. Khi chấm bộ chấm hành chính riêng, truyền chữ của đoạn đích và danh sách con của cha chuẩn. Lấy thời kỳ và mã cha từ `moc_goc` và `ma_hanh_chinh_goc`. Khi chấm Beam Search riêng, truyền các đoạn đích kèm loại nhãn và so mã tuyến với đáp án. Giữ riêng 448 câu mơ hồ và chấm tập ứng viên bằng `ma_xa_co_the`. Để chấm theo đầu ra thực tế của từng bước, nối kết quả với bộ đánh giá qua `id`.

Chạy riêng gán nhãn bằng lệnh dưới đây hoặc [notebook PhoBERT trên Colab](../../notebooks/colab/Danh-gia-gan-nhan-PhoBERT-Colab.ipynb). Chương trình chỉ đưa chữ gốc vào mô hình và tính điểm theo bộ ba vị trí bắt đầu, vị trí kết thúc và loại nhãn. Kết quả gồm `bao_cao.json` và `du_doan.jsonl.gz`. Mỗi dòng dự đoán có `id` và danh sách đoạn `[start, end, label]` theo thứ tự trong câu.

```powershell
python -m scripts.danh_gia_gan_nhan --model char_cnn_crf --checkpoint models/gan_nhan/char_cnn_crf_3fold/dang_dung.pt --jobs 3 --out reports/gan_nhan/kiem_thu_chinh_thuc/char_cnn_crf
```

Khi đã lưu dự đoán của cả hai mô hình trong thư mục báo cáo gán nhãn, dùng lệnh sau để chấm khôi phục. Báo cáo đo bốn lượt với dự đoán của từng mô hình, nhãn tham chiếu và các đoạn đích tham chiếu. Năm bộ chấm hành chính được đo riêng trên đoạn đích và cha tham chiếu của các câu có đáp án duy nhất. Kết quả tách theo mã ca, mốc hành chính và loại chi tiết dưới xã.

```powershell
python -m scripts.danh_gia_sau_gan_nhan --predictions reports/gan_nhan/kiem_thu_chinh_thuc --out reports/khoi_phuc/kiem_thu_chinh_thuc/danh_gia_sau_gan_nhan.json
```

Lệnh dưới đây tạo lại hai tệp cùng [thống kê và SHA-256](bo_du_lieu/kiem_thu_chinh_thuc/theo_buoc/THONG_KE.json) vào một thư mục mới.

```powershell
python -B -X utf8 -m scripts.du_lieu.tach_kiem_thu_chinh_thuc --out .cache/kiem_thu_theo_buoc
```

## Cách đọc và chấm

Mỗi dòng là một đối tượng JSON UTF-8. Đọc trực tiếp từ tệp gzip bằng Python. Trường `bo` và tiền tố ID trong bản ghi là định danh kỹ thuật từ lần sinh dữ liệu, dùng để đối chiếu dữ liệu với checkpoint.

```python
import gzip
import json

with gzip.open("data/du_lieu_khoi_phuc/bo_du_lieu/phat_trien/train.jsonl.gz", "rt", encoding="utf-8") as stream:
    row = json.loads(next(stream))
    print(row["cau_dau_vao"])
    print(row["nhan"])
```

- `cau_dau_vao` là chuỗi đưa vào module. `nhan` có `start`, `end`, `label`, `text` trên chuỗi này. Chỉ số ký tự Unicode bắt đầu từ 0 và `end` loại trừ. Nhãn hành chính kèm mã, cấp và thời kỳ. Có thể tạo BIO theo ký tự từ các đoạn.
- `ma_hanh_chinh_goc`, `moc_goc` và `dia_chi_sach` xác định đáp án cùng thời kỳ. Ca `00` có đầu vào trùng đáp án. Ca `01–10` dùng để kiểm thử mục tiêu khôi phục đúng 100% trên các mẫu xác định được đáp án.
- `trang_thai: "mo_ho"` xuất hiện khi nhiều tuyến hợp lệ cho cùng chữ hành chính sau phép làm bẩn đã dùng. Khi đó `dia_chi_sach` là `null` và `ma_xa_co_the` chứa các mã ứng viên. Chấm riêng trạng thái và ứng viên của các ca này. Tiêu chí hiện phát hiện va chạm do luật sinh, độ nhập nhằng ngoài các luật đó còn cần kiểm qua module.
- Ca `19` phủ định một xã/phường khác cùng thời kỳ. Ca `20` phủ định một tuyến thuộc thời kỳ kia. `vai_tro` phân biệt đích và phần bị loại. `quan_he_tham_chieu` ghi một đích địa bàn, chia địa bàn hoặc tuyến khác. Với mã có nhiều đích hoặc thiếu đối chiếu ở cấp xã, câu chỉ yêu cầu bỏ tuyến đối chiếu được ghi kèm.
- Ca `16` có `rut_gon_ten_rieng`. Mỗi bộ có 10.790 ca dùng tên xã/phường rút gọn có căn cứ từ tuyến cha. Các gốc còn lại dùng tên kèm cách viết tắt cấp và tỉnh/thành phù hợp.

[THONG_KE.json](bo_du_lieu/THONG_KE.json) ghi số dòng, gốc, mẫu mơ hồ, nhãn, bố cục, kích thước và SHA-256 của từng tệp. Đã đọc lại 560.952 dòng và kiểm tra 2.486.742 đoạn nhãn, mã nguồn, đáp án, giá trị dưới xã và chia tập. Kết quả kiểm tra trùng nguyên văn trong và giữa hai bộ là 0. Bốn tệp dữ liệu chiếm khoảng 41,5 MB.

## Sinh lại và kiểm tra

Dùng Python 3.11 trở lên. Chạy từ thư mục gốc dự án. Chọn thư mục đầu ra mới để giữ phiên bản dữ liệu đã có.

```powershell
python -B -X utf8 -m scripts.du_lieu.sinh_du_lieu_khoi_phuc --out data/du_lieu_khoi_phuc/datasets_rebuilt
python -B -X utf8 -m scripts.du_lieu.kiem_tra_du_lieu_khoi_phuc --out data/du_lieu_khoi_phuc/datasets_rebuilt
```

[Kho khuôn đã lọc](kho_khuon.json) có 150 khuôn từ `agy` và 78 khuôn cục bộ, gồm ca sạch và các khuôn thay thế sau khi rà. Các khuôn ca `20` được soạn cục bộ để chỉ rõ thời kỳ đích và thời kỳ bị phủ định. Bốn lượt `gemini-3.8-flash-medium` dùng 91.774 token. Bước sinh và kiểm tra JSONL chạy cục bộ với kho này.

Muốn tạo kho mới, chạy bốn lượt `agy` vào một thư mục làm việc rồi lọc sang tệp JSON mới. Giữ riêng kho khuôn của bộ kiểm thử chính thức với kho khuôn dùng để phát triển.

```powershell
python -B -X utf8 -m scripts.du_lieu.tao_kho_khuon_agy --work-dir .cache/kho_agy_tho
python -B -X utf8 -m scripts.du_lieu.khuon_khoi_phuc .cache/kho_agy_tho .cache/kho_khuon_moi.json
```
