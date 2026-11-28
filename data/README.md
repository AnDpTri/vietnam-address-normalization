# Dữ liệu chuẩn hóa địa chỉ tiếng Việt

`goc/bang_chuyen_doi_cu_moi/` chứa Excel nguồn của Cục Thống kê và thư mục con `phan_loai_chuyen_doi/` với sáu bảng đang dùng, tổng cộng **10.572 dòng** tại mốc **01/07/2025**. Bản đầu dùng hai danh mục hành chính và sáu bảng chuyển đổi. Dữ liệu ranh giới được lưu để đối chiếu khi có căn cứ về vị trí. [Danh mục nguồn](NGUON_DU_LIEU.json)

## Nguồn bảng chuyển đổi

[Bản Excel gốc của Cục Thống kê](<goc/bang_chuyen_doi_cu_moi/Bảng chuyển đổi mới cũ - Cục Thống kê.xlsx>) tải từ mục **Chuyển đổi ĐVHC mới-cũ**. Trang `Tổng hợp_không merge` có 10.571 dòng quan hệ. Sáu bảng dùng 10.570 dòng từ Excel, loại một dòng bãi bồi ven biển do huyện Kim Sơn quản lý và bổ sung hai quan hệ hành chính theo nghị quyết. [Cổng Danh mục hành chính](https://danhmuchanhchinh.nso.gov.vn/Default.aspx), [Excel công bố](https://danhmuchanhchinh.nso.gov.vn/TAPTIN/BangChuyendoi%C4%90VHCmoi_cu_final.xlsx), [34 nghị quyết](https://xaydungchinhsach.chinhphu.vn/toan-van-34-nghi-quyet-cua-ubtvqh-ve-sap-xep-cac-don-vi-hanh-chinh-cap-xa-119250616215143373.htm)

- Một phần xã Hòa Thắng, huyện Bắc Bình cũ chuyển vào xã Hồng Thái. Phần còn lại chuyển vào xã Hòa Thắng. [Nghị quyết 1671, khoản 46 và 51](https://xaydungchinhsach.chinhphu.vn/toan-van-nghi-quyet-so-1671-nq-ubtvqh15-sap-xep-cac-dvhc-cap-xa-cua-tinh-lam-dong-nam-2025-119250616201715664.htm)
- Toàn bộ huyện Kiên Hải chuyển thành đặc khu Kiên Hải. Bốn dòng tra theo xã cũ của huyện lấy từ Excel. [Nghị quyết 1654, khoản 94](https://xaydungchinhsach.chinhphu.vn/toan-van-nghi-quyet-so-1654-nq-ubtvqh15-sap-xep-cac-dvhc-cap-xa-cua-tinh-an-giang-nam-2025-119250616191813652.htm)

## Các bảng theo trường hợp chuyển đổi

| Bảng CSV | Số dòng | Điều kiện |
| --- | ---: | --- |
| [01 · Giữ nguyên xã phường và tỉnh thành](<goc/bang_chuyen_doi_cu_moi/phan_loai_chuyen_doi/01 - Giữ nguyên xã phường và tỉnh thành.csv>) | 79 | Giữ nguyên tên, loại và tỉnh/thành của đơn vị. |
| [02 · Giữ nguyên xã phường, đổi tỉnh thành](<goc/bang_chuyen_doi_cu_moi/phan_loai_chuyen_doi/02 - Giữ nguyên xã phường, đổi tỉnh thành.csv>) | 48 | Giữ nguyên tên và loại, đổi tỉnh/thành trực thuộc. |
| [03 · Nhập nguyên vào đơn vị mới](<goc/bang_chuyen_doi_cu_moi/phan_loai_chuyen_doi/03 - Nhập nguyên vào đơn vị mới.csv>) | 9.462 | Nhập toàn bộ đơn vị cũ vào một đích nhận nhiều đơn vị cũ. |
| [04 · Chia đơn vị cũ sang nhiều đơn vị mới](<goc/bang_chuyen_doi_cu_moi/phan_loai_chuyen_doi/04 - Chia đơn vị cũ sang nhiều đơn vị mới.csv>) | 972 | Đơn vị cũ chuyển sang nhiều đích theo diện tích hoặc dân số. |
| [05 · Chuyển huyện cũ thành đặc khu](<goc/bang_chuyen_doi_cu_moi/phan_loai_chuyen_doi/05 - Chuyển huyện cũ thành đặc khu.csv>) | 6 | Chuyển toàn bộ huyện cũ thành đặc khu. |
| [06 · Đổi tên hoặc loại đơn vị cùng cấp](<goc/bang_chuyen_doi_cu_moi/phan_loai_chuyen_doi/06 - Đổi tên hoặc loại đơn vị cùng cấp.csv>) | 5 | Một đích nhận toàn bộ một đơn vị cũ cùng cấp và đổi tên hoặc loại. |

## Cách đọc các trường

- Giữ mã dưới dạng chuỗi để bảo toàn số 0 ở đầu. Phía cũ có mã tỉnh, mã huyện và mã xã/phường/thị trấn. Sáu dòng cấp huyện có mã huyện ở cột tương ứng.
- `dong_cuc_thong_ke` là số dòng trong Excel gốc. Hai dòng bổ sung theo nghị quyết để trống cột này. Dùng `nghi_quyet`, `khoan` và `url_nghi_quyet` để tra văn bản. `ghi_chu_cuc_thong_ke` giữ cách ghi trong Excel, còn `pham_vi_chuyen` ghi phạm vi theo nghị quyết.
- `so_dich_truc_tiep` đếm số đích pháp lý của đơn vị cũ. Ba cột đếm và cờ phía đích tính theo cấp của đơn vị cũ trong dòng. Với Kiên Hải, bảng 05 tra cấp huyện và bảng 03 tra các xã thuộc huyện.
- `co_chuyen_dia_ban` ghi `1` khi quan hệ dùng để tra địa bàn của một địa chỉ. Hai dòng chuyển riêng dân số của xã Kỳ Lợi được đánh dấu `0`. Toàn bộ diện tích xã Kỳ Lợi chuyển vào phường Vũng Áng. [Nghị quyết 1665, khoản 62–64](https://xaydungchinhsach.chinhphu.vn/toan-van-nghi-quyet-so-1665-nq-ubtvqh15-sap-xep-cac-dvhc-cap-xa-cua-tinh-ha-tinh-nam-2025-119250616192817992.htm)

Các chỗ hiệu chỉnh tên hoặc mã so với Excel được ghi theo số dòng trong danh mục nguồn. Ví dụ, xã Tiên Sơn cũ thuộc thị xã Duy Tiên được ghi là xã theo hồ sơ của địa phương ngay trước sắp xếp. Tên đích Điềm Thụy dùng cách ghi theo Quyết định 19. Bảng 04 cũng ghi đúng thứ tự một phần xã Hải Hòa chuyển vào xã Hải Hòa và phần còn lại chuyển vào xã Hải Lạng. [Hồ sơ xã Tiên Sơn trước sắp xếp](https://thamvan.mae.gov.vn/Uploads/20062025/A720.6.%20BC%20DTM%20DA%20KDT%20DONG%20NAM%20TIEN%20SON-HA%20NAM.pdf), [Danh mục mã đích](https://www.nso.gov.vn/wp-content/uploads/2025/07/19_2025_qd-ttg_30062025-signed-6-143-da-nen.pdf), [Nghị quyết 1679, khoản 3 và 7](https://xaydungchinhsach.chinhphu.vn/toan-van-nghi-quyet-1679-nq-ubtvqh15-sap-xep-cac-don-vi-hanh-chinh-cap-xa-cua-tinh-quang-ninh-nam-2025-119250616230259772.htm)

## Mở các tệp mẫu

| Tệp mẫu | Nội dung |
| --- | --- |
| [ranh_gioi_sai_gon_tan_dinh.geojson](mau/ranh_gioi_sai_gon_tan_dinh.geojson) | Hai đối tượng ranh giới dạng `MultiPolygon`, có mã `26740` và `26737`. Có thể đọc như JSON hoặc mở bằng QGIS để xem bản đồ. |

## Định dạng và vai trò của từng bộ

```text
goc/
├── danh_muc_hanh_chinh/   Tên và mã đơn vị theo mốc
├── bang_chuyen_doi_cu_moi/ Excel nguồn của Cục Thống kê
│   └── phan_loai_chuyen_doi/ Sáu bảng dẫn xuất
├── ranh_gioi_hanh_chinh/  Ranh giới cấp tỉnh và cấp xã
└── van_ban_phap_ly/       Quyết định và nghị quyết
```

| Tệp trong `goc/` | Định dạng và nội dung | Dùng để |
| --- | --- | --- |
| [Danh mục hành chính trước sáp nhập (01-03-2025).json](<goc/danh_muc_hanh_chinh/Danh mục hành chính trước sáp nhập (01-03-2025).json>) | JSON v2.4.1 lồng ba cấp `tỉnh → District → Ward`. Bản cộng đồng mốc 01/03/2025 có 63 tỉnh/thành, 696 đơn vị cấp huyện và 10.035 đơn vị cấp xã. | Nhận diện tên và mã cũ. Cần đối chiếu thêm nếu lấy 30/06/2025 làm mốc chính xác. |
| [Danh mục hành chính sau sáp nhập (01-07-2025).json](<goc/danh_muc_hanh_chinh/Danh mục hành chính sau sáp nhập (01-07-2025).json>) | JSON v3.0.2 lồng hai cấp `tỉnh → Wards`, có `Code`, `FullName` và `ProvinceCode` ở bản ghi cấp xã. Có 34 tỉnh/thành và 3.321 đơn vị cấp xã. Bản lưu đã sửa mã Ba Chẽ và tên Phố Bảng theo Quyết định 19. | Tra tên và mã đích cho mốc 01/07/2025. Đối chiếu với [Quyết định 19/2025/QĐ-TTg](<goc/van_ban_phap_ly/Quyết định 19-2025 - Danh mục mã hành chính mới.pdf>). |
| [Bảng chuyển đổi mới cũ của Cục Thống kê](<goc/bang_chuyen_doi_cu_moi/Bảng chuyển đổi mới cũ - Cục Thống kê.xlsx>) | Excel gốc, trang không gộp ô có 10.571 dòng dữ liệu. | Tra số dòng nguồn của quan hệ chuyển đổi. |
| [Ranh giới tỉnh thành và xã phường (v4.1.0).geojson.zip](<goc/ranh_gioi_hanh_chinh/Ranh giới tỉnh thành và xã phường (v4.1.0).geojson.zip>) | ZIP gốc chứa 34 GeoJSON cấp tỉnh và 3.321 GeoJSON cấp xã. Mỗi tệp chứa `properties` và `geometry`. Tệp ranh giới xã Ba Chẽ dùng mã 06978 trong gói. Khi tra theo mã chuẩn 06970, dùng đường dẫn tệp ghi trong danh mục nguồn. | Tìm đa giác chứa một tọa độ. Cần kiểm tra mốc và độ chính xác của ranh giới, đặc biệt với điểm sát ranh. |
| [Ranh giới tỉnh thành - OCHA HDX (2025).geojson.zip](<goc/ranh_gioi_hanh_chinh/Ranh giới tỉnh thành - OCHA HDX (2025).geojson.zip>) | ZIP của OCHA/HDX. Lớp `vnm_admin1.geojson` có 34 đa giác cấp tỉnh. | Đối chiếu hình học cấp tỉnh. |
| [Quyết định 19-2025 - Danh mục mã hành chính mới.pdf](<goc/van_ban_phap_ly/Quyết định 19-2025 - Danh mục mã hành chính mới.pdf>), [Nghị quyết 1685-2025 - Sắp xếp xã phường TP Hồ Chí Minh.pdf](<goc/van_ban_phap_ly/Nghị quyết 1685-2025 - Sắp xếp xã phường TP Hồ Chí Minh.pdf>) | PDF văn bản chính thức về danh mục mã và sắp xếp cấp xã tại TP.HCM. | Kiểm tra tên, mã hoặc điều khoản gốc khi các bộ cộng đồng khác nhau. |

## Đối chiếu tên và mã giữa các nguồn

Hai JSON khớp tập mã trong bảng chuyển đổi theo từng mốc. Với địa chỉ cũ, nhận diện tỉnh, huyện và xã theo một trong hai cách ghi, sau đó tra `ma_xa_cu`. Có 186 mã cần tra thêm cách viết lấy từ danh mục lịch sử. Các giá trị này được ghi tại `catalog_alignment.old_name_aliases_by_ward_code` trong danh mục nguồn. Ví dụ, **Xã Thẩm Dương** trong danh mục lịch sử và **Xã Thẳm Dương** trong Nghị quyết 1673 cùng được tra bằng mã cũ `03115`. [Cổng Danh mục hành chính](https://danhmuchanhchinh.nso.gov.vn/Default.aspx), [Nghị quyết 1673](https://xaydungchinhsach.chinhphu.vn/toan-van-nghi-quyet-so-1673-nq-ubtvqh15-sap-xep-cac-dvhc-cap-xa-cua-tinh-lao-cai-nam-2025-119250616214156071.htm)

## Cách dùng với bài toán

1. **Nhận diện phần hành chính.** Dùng danh mục cũ để tra tỉnh, huyện và đơn vị cấp xã. Dùng danh mục mới để nhận diện địa chỉ đã theo mốc 01/07/2025. Mã tra cứu đi kèm mốc vì một số mã được dùng lại sau sắp xếp.
2. **Tra đích địa bàn.** Xét các dòng có `co_chuyen_dia_ban=1`. Nếu bảng xác định được một đích, dùng tên xã/phường/đặc khu và tỉnh/thành mới, rồi bỏ thành phần cấp huyện cũ. Ví dụ, phường Bến Nghé cũ có một đích là phường Sài Gòn.
3. **Giữ chi tiết địa chỉ đã nhập.** Giữ nội dung số nhà, hẻm/ngõ, đường, thôn/xóm và tổ dân phố. Chỉ thay tên hoặc số khi có văn bản áp dụng với đúng địa chỉ tại mốc dự án. [Công văn 4168/BNV-CQĐP, mục 5](https://phuoctan.dongnai.gov.vn/vi/van-ban/detail/Cong-van-so-4168-BNV-CQDP-ngay-23-6-2025-cua-Bo-Noi-vu-huong-dan-mot-so-noi-dung-ve-sap-xep-to-chuc-bo-may-va-don-vi-hanh-chinh-123/?download=1&id=0)
4. **Báo khi chưa xác định được đích.** Nếu địa bàn cũ có nhiều đích, giữ danh sách ứng viên và trả trạng thái chưa xác định khi thiếu căn cứ chọn. Ví dụ, địa bàn Đa Kao cũ có thể thuộc phường Sài Gòn hoặc phường Tân Định.

Đọc sáu bảng bằng Python từ thư mục gốc dự án. Danh mục nguồn liệt kê chính xác các tệp của bộ chuyển đổi.

```python
import csv
import json
from pathlib import Path

data = Path("data")
manifest = json.loads((data / "NGUON_DU_LIEU.json").read_text(encoding="utf-8"))
for relative_path in manifest["active_conversion_dataset"]["files_from_data"]:
    with (data / relative_path).open(encoding="utf-8-sig", newline="") as stream:
        row = next(csv.DictReader(stream))
        print(row["xa_cu"], row["xa_moi"], row["nghi_quyet"])
```

## Dữ liệu kiểm thử địa chỉ cũ sạch

Sáu bộ ca kiểm thử tương ứng sáu bảng chuyển đổi 01–06. Các tệp dùng JSONL UTF-8, mỗi dòng là một địa chỉ cũ sạch và đáp án ở mốc 01/07/2025.

| Bộ ca kiểm thử | Số ca |
| --- | ---: |
| [01 · Giữ nguyên xã phường và tỉnh thành](<kiem_thu/01 - Giữ nguyên xã phường và tỉnh thành.jsonl>) | 79 |
| [02 · Giữ nguyên xã phường, đổi tỉnh thành](<kiem_thu/02 - Giữ nguyên xã phường, đổi tỉnh thành.jsonl>) | 48 |
| [03 · Nhập nguyên vào đơn vị mới](<kiem_thu/03 - Nhập nguyên vào đơn vị mới.jsonl>) | 9.462 |
| [04 · Chia đơn vị cũ sang nhiều đơn vị mới](<kiem_thu/04 - Chia đơn vị cũ sang nhiều đơn vị mới.jsonl>) | 441 |
| [05 · Chuyển huyện cũ thành đặc khu](<kiem_thu/05 - Chuyển huyện cũ thành đặc khu.jsonl>) | 6 |
| [06 · Đổi tên hoặc loại đơn vị cùng cấp](<kiem_thu/06 - Đổi tên hoặc loại đơn vị cùng cấp.jsonl>) | 5 |

Các bộ 01–04 và 06 dùng đầu vào từ cấp xã trở lên, mỗi mã cấp xã có một ca. Bộ 05 dùng đầu vào từ cấp huyện trở lên, mỗi huyện có một ca chuyển trực tiếp sang đặc khu. Khi chạy test, đưa trường `dia_chi_dau_vao` vào hệ thống và dùng trường `mong_doi` để so kết quả. Trường `ma_xa_cu` hoặc `ma_huyen_cu` giúp truy căn cứ.

Nhóm 04 có 440 ca mang trạng thái `chua_xac_dinh_dich`, đặt `dia_chi_moi` là `null` và kèm `dich_co_the`. Đối chiếu ứng viên theo tập mã đích. Ca xã Kỳ Lợi có một đích địa bàn là phường Vũng Áng. Đáp án lấy tên đầy đủ từ danh mục mới và chỉ xét quan hệ có `co_chuyen_dia_ban=1`.

## Dữ liệu phát triển và kiểm thử chính thức

Hai bộ đã sinh đủ 560.952 dòng JSONL nén gzip, gồm một ca sạch và 20 ca bẩn cho mỗi địa chỉ gốc ở mỗi bộ. Bộ phát triển chia train, dev và kiểm tra nội bộ. Bộ kiểm thử chính thức dành cho đánh giá end-to-end. [Định dạng, số lượng và cách đọc](du_lieu_khoi_phuc/README.md)
