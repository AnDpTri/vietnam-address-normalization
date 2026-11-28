# Chuẩn hóa địa chỉ tiếng Việt

Dự án tách việc khôi phục địa chỉ theo thời kỳ của đầu vào khỏi việc chuyển đổi sang địa giới sau sáp nhập.

| Thư mục | Nội dung |
|---|---|
| `src/chuan_hoa_dia_chi/` | Danh mục, đọc bảng chuyển đổi, mã hóa và suy luận của từng mô hình khôi phục |
| `training/` | Đọc tập huấn luyện, chạy fold, tính điểm và lưu checkpoint |
| `scripts/du_lieu/` | Sinh địa chỉ bẩn, chia fold, trích nhãn và kiểm tra dữ liệu |
| `notebooks/` | Notebook chạy huấn luyện trên Colab và Kaggle |
| `data/` | Danh mục nguồn, bảng chuyển đổi, dữ liệu khôi phục và các bộ kiểm thử |
| `models/` | Checkpoint và báo cáo đã lưu từ các lượt huấn luyện |
| `reports/` | Báo cáo đánh giá khôi phục toàn luồng |
| `.cache/` | Tệp trung gian cục bộ và kết quả chẩn đoán |

## Chạy từ thư mục dự án

Dùng Python 3.11 trở lên. Cài PyTorch trong môi trường dùng để suy luận hoặc huấn luyện. Cài mã dự án dưới dạng editable để các lệnh trong `training/` và `scripts/` import được cùng một mã nguồn.

```powershell
python -m pip install -e .
python -m training.gan_nhan.kfold --help
python -m training.cham_hanh_chinh.train --help
python -m scripts.du_lieu.tao_du_lieu_cham_hanh_chinh --help
```

Tài liệu theo phần nằm ở [dữ liệu](data/README.md), [Colab](notebooks/colab/README.md), [Kaggle](notebooks/kaggle/README.md) và [nhật ký dự án](NHAT_KY.md).

## Khôi phục địa chỉ

```python
from pathlib import Path
from chuan_hoa_dia_chi.khoi_phuc.pipeline import BoKhoiPhuc

bo_khoi_phuc = BoKhoiPhuc.tu_thu_muc(Path("data"), Path("models"))
ket_qua = bo_khoi_phuc.khoi_phuc("12/6 duong Vuon Xanh, Truc Bach, quan Ba Dinh, HN")
print(ket_qua.trang_thai, ket_qua.dia_chi_sach)
```

Kết quả có địa chỉ sạch theo thời kỳ của đầu vào, mã từng cấp của tuyến được chọn và các ứng viên Beam Search. Hai cây dùng chung cách duyệt. Mỗi cây và cấp có trọng số riêng. Bước nhận địa chỉ đích xử lý các câu có dấu hiệu phủ định hoặc đính chính. Điểm Beam Search cộng log xác suất có điều kiện trong từng nhóm con. Độ rộng mặc định là 4.

Đánh giá cả bốn phân vùng của bộ phát triển bằng chuỗi gốc. Báo cáo tách ba fold và phần kiểm tra nội bộ, với chi tiết theo mã ca và thời kỳ. Checkpoint theo fold dùng cho ba lượt kiểm chứng. Phần kiểm tra nội bộ dùng checkpoint gán nhãn đã chọn sẵn và các bộ chấm fold 3.

```powershell
python -m scripts.danh_gia_khoi_phuc --out reports/khoi_phuc/phat_trien
```

## Chuẩn hóa sang địa giới mới

```python
from chuan_hoa_dia_chi.pipeline import ChuanHoaDiaChi

he_thong = ChuanHoaDiaChi.tu_thu_muc("data", "models")
ket_qua = he_thong.xu_ly("251, đường Phúc Xá, phường Phúc Xá, quận Ba Đình, thành phố Hà Nội")
print(ket_qua.trang_thai, ket_qua.dia_chi_moi, ket_qua.ma_xa_moi)
```

Với tuyến đã khôi phục, `BoChuanHoa.theo_ma(moc, ma, chi_tiet)` tra trực tiếp danh mục và bảng chuyển đổi. Dùng mã dạng chuỗi. Các đích chuyển đổi chỉ lấy từ những dòng có `co_chuyen_dia_ban=1`. Tên hành chính ở đầu ra lấy từ danh mục mới và các chi tiết dưới xã lấy từ kết quả khôi phục.

- `da_chuan` áp dụng cho tuyến đã ở mốc mới. `da_chuyen_doi` áp dụng khi tuyến cũ có một đích xác định.
- `chua_xac_dinh_dich` trả danh sách `dich_co_the` khi địa bàn cũ có nhiều đích. `khoi_phuc_mo_ho` ghi nhận ngữ cảnh ở bước khôi phục còn nhiều tuyến.
- Sáu ca chuyển huyện thành đặc khu nhận mã huyện cũ, ví dụ `BoChuanHoa.tu_thu_muc("data").theo_ma("cu", {"huyen": "318"})`. Có thể import `BoChuanHoa` từ `chuan_hoa_dia_chi.conversion`.

Chấm end-to-end trên bộ phát triển bằng chuỗi gốc và lưu các phân vùng riêng. Đáp án chuẩn hóa dùng ca chuyển đổi sạch cho mã cũ và danh mục mới cho mã mới. Một ca khớp khi trạng thái và toàn bộ địa chỉ đích hoặc tập đích cùng khớp.

```powershell
python -m scripts.danh_gia_chuan_hoa --out reports/chuan_hoa/phat_trien
```

Chạy riêng module khôi phục trên bộ kiểm thử chính thức bằng checkpoint đã chốt. Báo cáo tách các câu có một đáp án, các câu mơ hồ, từng thời kỳ và 21 mã ca.

```powershell
python -m scripts.danh_gia_khoi_phuc --fold danh_gia --out reports/khoi_phuc/kiem_thu_chinh_thuc
```
