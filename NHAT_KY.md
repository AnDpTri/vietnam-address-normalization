# Nhật ký dự án chuẩn hóa địa chỉ tiếng Việt

Thêm các mốc làm việc vào nhật ký theo thứ tự. Khi có kết luận hoặc quyết định mới, cập nhật cả trạng thái hiện tại và việc tiếp theo.

## Trạng thái hiện tại

**Giai đoạn** · Đã nối gán nhãn, chọn đoạn đích, chấm ứng viên trên hai cây Beam Search, khôi phục chi tiết dưới xã và chuẩn hóa theo bảng chuyển đổi. Đường chạy mặc định dùng Char-CNN + CRF. Có thể dùng PhoBERT + Viterbi để chạy đối chứng với cùng năm bộ chấm.

**Kết quả hiện có** · Hai danh mục chứa **10.035 mã cấp xã cũ** và **3.321 mã cấp xã mới** đã nối với bảng chuyển đổi. Sáu bảng dẫn xuất có **10.572 dòng** và được đặt cạnh Excel nguồn. Phần số nhà, đường, thôn/xóm và tổ dân phố lấy từ địa chỉ đầu vào. Đã tách ca kiểm thử địa chỉ cũ sạch thành sáu bộ theo bảng chuyển đổi, gồm 10.035 ca cấp xã và sáu ca cấp huyện.

**Kiểm thử chính thức** · Giữ bản gốc 280.476 câu cho lượt chạy toàn luồng. Đã tách hai tệp cùng ID để chấm riêng gán nhãn và các bước sau gán nhãn. PhoBERT đạt **91,48% khớp toàn bộ nhãn** và **83,39% khớp nguyên địa chỉ sạch cùng thời kỳ**. Hai ca phủ định 19–20 còn vướng ở bước chọn địa chỉ đích. [Kết quả theo bước](reports/khoi_phuc/kiem_thu_chinh_thuc/danh_gia_sau_gan_nhan.json)

### Bài toán đã thống nhất

> Cho một chuỗi địa chỉ tiếng Việt có thể được viết chưa chuẩn và có thể sử dụng địa giới hành chính trước hoặc sau ngày 01/07/2025. Hãy đưa địa chỉ đó về một cách ghi thống nhất theo địa giới có hiệu lực tại mốc 01/07/2025, sao cho kết quả vẫn chỉ cùng một địa điểm.

Hai cách ghi của cùng một địa điểm cần dẫn đến cùng một địa chỉ chuẩn trong phạm vi hỗ trợ. Khi đưa địa chỉ đã chuẩn hóa vào lại hệ thống, kết quả cần giữ nguyên.

### Giả định đang cân nhắc

- **Đầu vào đủ thành phần.** Hướng ưu tiên là giả định địa chỉ có đủ các thành phần phù hợp với địa điểm. Ví dụ, địa chỉ nông thôn có thể bắt đầu từ thôn nếu nơi đó vốn không có số nhà hay tên đường.
- **Đầu vào có thể viết chưa chuẩn.** Các dạng cần thử gồm thiếu dấu, viết tắt, sai chính tả, đảo thứ tự có dấu hiệu nhận diện, địa chỉ lẫn trong lời nhắn và tự đính chính. Ca chấm khôi phục chính xác cần có đủ căn cứ nhận diện một địa chỉ gốc.
- **Giới hạn theo độ bao phủ của dữ liệu.** Tập chuẩn chỉ nhận địa chỉ có đủ căn cứ xác định một đích duy nhất tại mốc 01/07/2025. Nếu đơn vị cũ bị chia, cần căn cứ vị trí của địa chỉ để chọn đích. Dữ liệu đang dùng giới hạn ở sáu bảng quan hệ trực tiếp theo mốc đã chọn.

## Các mốc làm việc

### 1. Khởi động lại dự án

Dự án trước đây nằm ở `D:\nlp_chuan_hoa_dia_chi`. Sau khi kiểm tra bản đang phát triển, ta thống nhất để bản cũ tại chỗ làm tài liệu tham chiếu và xây dựng lại từng bước trong thư mục riêng `D:\nlp_chuan_hoa_dia_chi_moi`.

Cuộc trao đổi quay lại câu hỏi gốc về mục tiêu trước khi quyết định dữ liệu, định dạng đầu ra, cách xử lý hay mô hình. Từ đó hình thành phát biểu bài toán ở phần trạng thái hiện tại, cùng hai hướng đang cân nhắc là giả định đầu vào đủ thành phần và giới hạn bài toán theo độ bao phủ của dữ liệu.

### 2. Làm rõ tác động của đợt sắp xếp hành chính

Từ ngày 01/07/2025, chính quyền địa phương vận hành theo mô hình hai cấp, gồm cấp tỉnh và cấp xã. Tên quận/huyện trong địa chỉ cũ vẫn có thể giúp nhận diện địa điểm. Địa giới cấp tỉnh và cấp xã cũng được sắp xếp lại. [Luật Tổ chức chính quyền địa phương](https://vanban.chinhphu.vn/?classid=1&docid=214553&pageid=27160), [Nghị quyết 202/2025/QH15](https://vanban.chinhphu.vn/?classid=1&docid=213930&orggroupid=1&pageid=27160)

### 3. Xác định các trường hợp chuyển địa giới cũ sang mới

| Trường hợp | Ví dụ |
| --- | --- |
| Xã/phường giữ nguyên, địa chỉ mới bỏ cấp huyện | Xã Thạnh An, huyện Cần Giờ, TP.HCM → xã Thạnh An, TP.HCM. [Nghị quyết 1685, khoản 164](https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/6/1685-nq.signed.pdf) |
| Xã giữ nguyên nhưng đổi tỉnh/thành trực thuộc | Xã Long Sơn, TP. Vũng Tàu, tỉnh Bà Rịa – Vũng Tàu → xã Long Sơn, TP.HCM. [Địa chỉ trụ sở các xã, phường mới](https://tphcm.chinhphu.vn/dia-chi-tru-so-168-phuong-xa-moi-o-tphcm-tu-ngay-1-7-101250626094828113.htm) |
| Nhiều đơn vị cũ nhập nguyên vào một đơn vị mới | Thị trấn Kim Long, xã Bàu Chinh và xã Láng Lớn → xã Kim Long. Tên Kim Long được dùng lại cho đơn vị có loại và địa bàn mới. [Nghị quyết 1685, khoản 155](https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/6/1685-nq.signed.pdf) |
| Một đơn vị cũ bị chia cho nhiều đơn vị mới | Phường Đa Kao cũ → phường Sài Gòn hoặc phường Tân Định. Phường Sài Gòn mới đồng thời nhận toàn bộ kiểm thử chính thứcến Nghé và một phần Nguyễn Thái Bình, nên trên cùng khu vực có thể xảy ra cả chia lẫn nhập. [Nghị quyết 1685, khoản 1–3](https://xaydungchinhsach.chinhphu.vn/toan-van-nghi-quyet-so-1685-nq-ubtvqh15-sap-xep-cac-dvhc-cap-xa-cua-thanh-pho-chi-minh-nam-2025-119250616211341304.htm) |
| Đơn vị cũ chuyển loại và cấp | Toàn bộ huyện Côn Đảo, tỉnh Bà Rịa – Vũng Tàu → đặc khu Côn Đảo, TP.HCM. [Nghị quyết 1685, khoản 163](https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/6/1685-nq.signed.pdf), [Nghị quyết 202/2025/QH15](https://vanban.chinhphu.vn/?classid=1&docid=213930&orggroupid=1&pageid=27160) |

**Hệ quả đối với dữ liệu.** Khi đơn vị cũ đã được nhận diện và toàn bộ địa bàn của nó thuộc một đích, có thể tra bảng đối chiếu. Khi đơn vị cũ bị chia, bảng chỉ cho biết danh sách đích có thể có. Muốn đưa một địa chỉ cụ thể trong nhóm này vào phạm vi hỗ trợ, cần căn cứ xác định nó thuộc phần địa bàn nào, ví dụ tọa độ của địa chỉ đi kèm ranh giới mới.

### 4. Khảo sát nguồn dữ liệu công khai

| Nguồn | Đã kiểm tra | Cách dùng cho dự án |
| --- | --- | --- |
| **Cục Thống kê và Quyết định 19/2025/QĐ-TTg** | Cổng tra cứu có hướng dẫn chọn ngày và xuất Excel. Truy cập trực tiếp bị hết thời gian chờ trong lượt này. Quyết định 19 quy định mã và tên của 34 tỉnh/thành và 3.321 đơn vị cấp xã từ 01/07/2025. | Dùng danh mục theo ngày để xác minh tên, mã, cấp và đơn vị trực thuộc. [Cổng Cục Thống kê](https://danhmuchanhchinh.nso.gov.vn/Default.aspx), [Hướng dẫn tra cứu](https://danhmuchanhchinh.nso.gov.vn/HDSD_DMHC_Web.htm), [Quyết định 19](https://vanban.chinhphu.vn/?classid=1&docid=214409&pageid=27160) |
| **Vietnamese Provinces Database** | Đọc JSON bản `v2.4.1` (danh mục mốc 01/03/2025), đếm được 63 tỉnh/thành, 696 đơn vị cấp huyện và 10.035 đơn vị cấp xã. Bản `v3.0.2` theo mốc 01/07/2025 có 34 tỉnh/thành và 3.321 đơn vị cấp xã. Kho công bố giấy phép MIT. | Hai bản cố định thuận tiện để thử nối mã. Danh mục cũ vẫn cần đối chiếu với ngày 30/06/2025 nếu dùng làm chuẩn. [Bản cũ](https://github.com/thanglequoc/vietnamese-provinces-database/releases/tag/v2.4.1), [Bản mới](https://github.com/thanglequoc/vietnamese-provinces-database/releases/tag/v3.0.2), [Kho và giấy phép](https://github.com/thanglequoc/vietnamese-provinces-database) |
| **Nghị quyết sắp xếp và bảng đối chiếu cộng đồng** | Đọc 12.216 dòng CSV của Dorabot có số nghị quyết, khoản và phạm vi chuyển. Kiểm tra Bến Nghé và Đa Kao thấy khớp Nghị quyết 1685. Bảng HuyChuong có 10.618 dòng, gồm 32 dòng bỏ trống mã cũ và có cập nhật đến 20/09/2026. Cả hai công bố CC BY 4.0. | Dùng nghị quyết làm căn cứ. Dorabot là ứng viên để dựng bảng mốc 01/07/2025. HuyChuong hữu ích để đối chiếu mã, với điều kiện khớp thời điểm hiệu lực. Các số trên là số dòng của từng tệp. [34 nghị quyết cấp xã](https://xaydungchinhsach.chinhphu.vn/toan-van-34-nghi-quyet-cua-ubtvqh-ve-sap-xep-cac-don-vi-hanh-chinh-cap-xa-119250616215143373.htm), [Dorabot](https://github.com/Dorabot-io/sap-nhap-2025), [HuyChuong](https://github.com/HuyChuong/vietnam-administrative-units) |
| **Ranh giới hành chính** | Bản đồ tra cứu hành chính có lớp cấp xã. Đã tải hai GeoJSON cấp phường Sài Gòn (`26740`) và Tân Định (`26737`) từ bản `v4.1.0` của Vietnamese Provinces Database và kiểm tra chúng có hình học `MultiPolygon`. Gói GeoJSON của OCHA/HDX kiểm tra được có 34 đơn vị cấp tỉnh. | GeoJSON cấp xã là ứng viên để xác định phường chứa tọa độ của địa chỉ. Cần kiểm tra thời điểm của lớp ranh giới, độ khớp với nghị quyết và điều kiện sử dụng của nguồn bản đồ gốc trước khi phân phối lại. [Bản đồ tra cứu](https://sapnhap.bando.com.vn/), [GeoJSON cấp xã](https://github.com/thanglequoc/vietnamese-provinces-database/releases/tag/v4.1.0), [OCHA/HDX](https://data.humdata.org/dataset/cod-ab-vnm) |
| **OpenStreetMap và Geofabrik** | Kiểm tra được liên kết tải bản PBF Việt Nam. Mẫu trích xuất nhỏ ở trung tâm TP.HCM có 4 đối tượng mang cả số nhà và tên đường. Dữ liệu OSM dùng ODbL. | Ứng viên làm nguồn địa chỉ có tọa độ. Mẫu trên xác nhận có dữ liệu dạng này, độ phủ toàn quốc và chất lượng nhãn hành chính còn phải đo. [Geofabrik Việt Nam](https://download.geofabrik.de/asia/vietnam.html), [Thẻ địa chỉ OSM](https://wiki.openstreetmap.org/wiki/Key:addr:*), [Giấy phép OSM](https://www.openstreetmap.org/copyright) |
| **Địa chỉ công khai và Vietnam Post** | Cổng Chính phủ công bố danh sách địa chỉ trụ sở 168 phường, xã và đặc khu của TP.HCM. Vietnam Post công bố công cụ đổi địa chỉ cũ–mới, nhưng truy cập trực tiếp trả HTTP 403 trong lượt kiểm tra và chưa xác minh được tệp tải hàng loạt hay giấy phép phân phối. | Có thể dùng địa chỉ trụ sở làm ca kiểm chứng. Hiện xếp Vietnam Post vào nhóm công cụ tra cứu cần xác minh thêm. [Địa chỉ trụ sở TP.HCM](https://tphcm.chinhphu.vn/dia-chi-tru-so-168-phuong-xa-moi-o-tphcm-tu-ngay-1-7-101250626094828113.htm), [Công bố của Vietnam Post](https://vnpost.vn/en/hoat-dong-nganh/buu-dien-viet-nam-khong-gian-doan-khong-phat-sinh-chi-phi-cho-nguoi-dan-khi-thay-doi-dia-gioi-hanh-chinh) |

**Hai địa chỉ đối chiếu được từ nguồn công khai.** Số 86 Lê Thánh Tôn từ phường Bến Nghé, Quận 1 sang phường Sài Gòn. Số 30 Phùng Khắc Khoan từ phường Đa Kao, Quận 1 sang phường Tân Định. Ca thứ hai có bằng chứng ở cấp địa chỉ cụ thể, đủ để chọn một trong hai đích của Đa Kao. [Danh sách địa chỉ trụ sở TP.HCM](https://tphcm.chinhphu.vn/dia-chi-tru-so-168-phuong-xa-moi-o-tphcm-tu-ngay-1-7-101250626094828113.htm)

### 5. Đếm dữ liệu địa chỉ công khai trên toàn quốc

Taginfo của Geofabrik cho bản trích xuất OpenStreetMap Việt Nam ghi nhận các số dưới đây theo dữ liệu đến **04:14 ngày 26/11/2026, giờ Việt Nam**. Có thể tải dữ liệu đối tượng ở định dạng PBF. [Trang tải Geofabrik](https://download.geofabrik.de/asia/vietnam.html), [Giấy phép OSM](https://www.openstreetmap.org/copyright)

| Điều kiện | Số đối tượng OSM |
| --- | ---: |
| Có thẻ số nhà `addr:housenumber` | 86.349 |
| Có thẻ tên đường `addr:street` | 94.139 |
| Có cả số nhà và tên đường | 75.166 |
| Có cả số nhà và tên khu dân cư `addr:place` | 5.078 |
| Có thẻ chuỗi địa chỉ `addr:full` | 682 |

Các nhóm có thể chồng nhau. Các số này đếm đối tượng bản đồ theo thẻ. Số địa chỉ duy nhất sau khi gộp trùng, xác minh thành phần và đối chiếu địa giới vẫn cần đo. OpenStreetMap là nguồn đầu vào để tạo mẫu, còn số cặp địa chỉ cũ–mới đủ căn cứ sẽ tính sau bước đối chiếu. [Thống kê số nhà](https://taginfo.geofabrik.de/asia:vietnam/api/4/key/stats?key=addr%3Ahousenumber), [Thống kê tên đường](https://taginfo.geofabrik.de/asia:vietnam/api/4/key/stats?key=addr%3Astreet), [Thống kê địa chỉ dạng chuỗi](https://taginfo.geofabrik.de/asia:vietnam/api/4/key/stats?key=addr%3Afull), [Thống kê các thẻ đi cùng số nhà](https://taginfo.geofabrik.de/asia:vietnam/api/4/key/combinations?key=addr%3Ahousenumber&query=addr%3A)

### 6. Làm rõ dữ liệu trước chuẩn hóa và các thành phần địa chỉ

**OpenStreetMap là dữ liệu nguồn cho dự án.** Số liệu mục 5 đếm các đối tượng bản đồ có thẻ như `addr:housenumber`, `addr:street` hoặc `addr:full`. Dữ liệu đã được người đóng góp ghi thành thẻ, còn cách viết, mức đầy đủ và mốc địa giới của từng bản ghi cần được kiểm tra. Ngày chụp dữ liệu cho biết bản đồ được trích xuất đến thời điểm nào. Muốn xác định địa chỉ dùng địa giới cũ hay mới, cần đối chiếu nội dung của bản ghi với danh mục theo mốc. Các cặp địa chỉ đầu vào và địa chỉ chuẩn sẽ cần căn cứ riêng để kiểm chứng. [Định dạng thẻ địa chỉ OSM](https://wiki.openstreetmap.org/wiki/Key:addr:*), [Bản trích xuất Geofabrik](https://download.geofabrik.de/asia/vietnam.html)

**Phạm vi của văn bản năm 2025.** Các nghị quyết sắp xếp cung cấp căn cứ chuyển đơn vị hành chính cấp tỉnh và cấp xã. Một điều khoản chia xã/phường cũ có thể cho biết các đơn vị đích mà vẫn cần dữ liệu bổ sung để xác định đích của từng địa chỉ. [Nghị quyết 76, Điều 1](https://vanban.chinhphu.vn/?docid=213382&pageid=27160), [Nghị quyết 1685, khoản 1–2](https://xaydungchinhsach.chinhphu.vn/toan-van-nghi-quyet-so-1685-nq-ubtvqh15-sap-xep-cac-dvhc-cap-xa-cua-thanh-pho-chi-minh-nam-2025-119250616211341304.htm)

- **Thôn, xóm, tổ dân phố** có thể giúp xác định địa điểm thuộc xã/phường nào. Bộ Nội vụ có hướng dẫn riêng về việc chuyển thôn thành tổ dân phố, chuyển theo chiều ngược lại và đổi tên do trùng tên trong đơn vị mới. Muốn đổi chính xác một tên cụ thể cần quyết định tương ứng của địa phương. [Hướng dẫn của Bộ Nội vụ ngày 23/06/2025](https://xaydungchinhsach.chinhphu.vn/sap-xep-dvhc-huong-dan-chuyen-doi-thon-to-dan-pho-co-cau-to-chuc-nhan-su-ubnd-dac-khu-119250623171117856.htm)
- **Số nhà, tên đường, ngõ/hẻm** giúp định vị địa chỉ, nhất là khi xã/phường cũ bị chia. Chuyển địa giới theo nghị quyết không tự đổi số nhà hoặc tên đường. Việc đánh lại số nhà hoặc đổi tên đường có quy định và văn bản riêng. Một tên đường có thể ứng với nhiều địa điểm nếu đường đi qua ranh giới. [Quy định đánh số nhà của Bộ Xây dựng](https://vanban.chinhphu.vn/?docid=217000&pageid=27160), [Ví dụ văn bản riêng về tên đường tại Huế](https://hue.gov.vn/Portals/0/Uploads/VBPL/Nam2025/Thang6/000.00.00.K57-14-2025-NQ-HDND-2025-PL2.pdf)

**Hướng xử lý đề xuất.** Tách việc sửa cách viết khỏi việc xác định địa giới đích. Chuẩn hóa cách viết của thành phần chi tiết và dùng chúng làm căn cứ định vị khi có dữ liệu. Việc thay giá trị thực tế của thôn, đường hoặc số nhà cần nguồn xác nhận cho đúng địa chỉ và đúng thời điểm.

### 7. Kiểm tra nguồn gốc và độ đầy đủ của địa chỉ OpenStreetMap

**Nguồn gốc.** Cộng đồng OpenStreetMap ghi địa chỉ qua khảo sát thực địa, hiểu biết địa phương, ảnh được phép sử dụng và các đợt nhập dữ liệu có giấy phép tương thích. Ảnh từ trên cao chủ yếu giúp vẽ hình học và xác định vị trí. Số nhà và tên đường cần căn cứ đọc được hoặc nguồn địa chỉ phù hợp. Geofabrik cập nhật bản sao OSM và cắt theo vùng để cung cấp tệp PBF Việt Nam. [Cách OpenStreetMap thu thập dữ liệu](https://www.openstreetmap.org/about), [Hướng dẫn ghi địa chỉ](https://wiki.openstreetmap.org/wiki/Addresses), [Hướng dẫn nhập dữ liệu](https://wiki.openstreetmap.org/wiki/Import/Guidelines), [Quy trình Geofabrik](https://osm-internal.download.geofabrik.de/technical.html)

**Độ đầy đủ và khả năng truy nguồn.** Cùng bản thống kê ở mục 5, trong 86.349 đối tượng có số nhà, 75.166 có cả tên đường, 28.118 có `addr:subdistrict`, 27.089 có `addr:district`, 21.618 có `addr:province` và 758 có thẻ nguồn chung `source`. Taginfo ghi nhận 0 đối tượng mang đúng thẻ `source:addr` trong bản trích xuất này. Nguồn có thể được ghi ở nơi khác, ví dụ ghi chú của lần chỉnh sửa. Các số này đo sự có mặt của thẻ, chưa đo độ đúng của giá trị. [Thống kê các trường đi cùng số nhà](https://taginfo.geofabrik.de/asia:vietnam/api/4/key/combinations?key=addr%3Ahousenumber&query=addr%3A), [Thống kê thẻ nguồn chung](https://taginfo.geofabrik.de/asia:vietnam/api/4/key/combinations?key=addr%3Ahousenumber&query=source), [Thống kê thẻ nguồn địa chỉ](https://taginfo.geofabrik.de/asia:vietnam/api/4/key/stats?key=source%3Aaddr)

**Sai khác về cách ghi.** Trong số các giá trị đã kiểm tra, `addr:subdistrict` chứa cả tên phường và tên phân khu. `addr:district` chứa cả `Quận 7` và `Phường Cầu Giấy`. Mốc trích xuất năm 2026 vì thế không đủ để suy ra địa giới của bản ghi, tên khóa cũng không đủ để suy ra cấp hành chính của giá trị. Cần đối chiếu danh mục theo mốc và bằng chứng về vị trí. [Giá trị trường dưới cấp huyện](https://taginfo.geofabrik.de/asia:vietnam/api/4/key/values?key=addr%3Asubdistrict&rp=12&page=1&sortname=count_all&sortorder=desc), [Giá trị trường cấp huyện](https://taginfo.geofabrik.de/asia:vietnam/api/4/key/values?key=addr%3Adistrict&rp=12&page=1&sortname=count_all&sortorder=desc)

**Hệ quả cho dự án.** Dùng OSM để lấy ứng viên địa chỉ có vị trí. Kiểm tra các thành phần, gộp bản ghi trùng và đối chứng trường hành chính trước khi dùng làm đáp án. Cần nguồn độc lập để đo tỷ lệ bao phủ theo khu vực và làm căn cứ cho những ca nằm gần ranh giới hoặc thuộc xã/phường cũ bị chia.

**Nguồn riêng để đối chiếu.** Vietnam Post mô tả việc thu thập thực địa có gắn tọa độ, thời điểm và ảnh. Đơn vị này công bố hơn 23 triệu địa chỉ trong cơ sở dữ liệu của họ vào năm 2025. Đây là số do Vietnam Post công bố và thuộc một bộ khác. Quyền truy cập hàng loạt và quyền phân phối lại bộ đó còn cần xác minh. [Phương pháp thu thập của Vietnam Post](https://vnpost.vn/en/hoat-dong-nganh/thang-12019-se-hoan-thanh-viec-thu-thap-du-lieu-ban-do-so-viet-nam), [Công bố quy mô và công cụ chuyển đổi](https://vnpost.vn/en/hoat-dong-nganh/buu-dien-viet-nam-khong-gian-doan-khong-phat-sinh-chi-phi-cho-nguoi-dan-khi-thay-doi-dia-gioi-hanh-chinh)

### 8. Tải dữ liệu, xác minh tệp và mở mẫu xem

Đã tải 11 tệp gốc vào `data/goc/`, tổng dung lượng 427.863.123 byte. Gồm danh mục hành chính JSON theo hai mốc, CSV Dorabot và HuyChuong, hai gói GeoJSON, bản OpenStreetMap PBF và hai văn bản PDF. Đã kiểm tra SHA-256 của cả 11 tệp theo `data/NGUON_DU_LIEU.json` và kiểm tra được nội dung hai gói ZIP.

Đã xác minh MD5 của PBF với Geofabrik và đọc trực tiếp bằng Pyosmium. Tệp có 86.349 đối tượng ghi số nhà, trong đó 75.166 đối tượng ghi cả số nhà và tên đường. Gói ranh giới v4.1.0 chứa 34 tệp cấp tỉnh và 3.321 tệp cấp xã. Tập mã cấp xã trong gói khớp tập mã của danh mục mới v3.0.2. Độ chính xác của ranh giới tại từng địa chỉ còn chờ đối chứng.

Đã tạo ba tệp trong `data/mau/` gồm 15 điểm trích từ PBF, 4 dòng đối chiếu từ Dorabot và GeoJSON của phường Sài Gòn cùng phường Tân Định. Đã mở mẫu địa chỉ OSM trong VS Code. `data/README.md` giải thích định dạng, các trường và cách dùng từng nguồn.

Danh mục cũ đang dùng để thử là bản 01/03/2025. Cần xác minh các thay đổi đến 30/06/2025 trước khi dùng làm danh mục ngay trước sáp nhập. Bộ địa chỉ Vietnam Post chưa có kênh tải hàng loạt đã xác minh.

### 9. Đổi tên các tệp dữ liệu gốc

Đã đổi tên 11 tệp trong `data/goc/` để dễ nhận ra loại dữ liệu, cấp hành chính và nguồn hoặc mốc dữ liệu. Tên tệp OpenStreetMap dùng ngày của bản dữ liệu theo giờ Việt Nam. Đường dẫn tải gốc, phiên bản nguồn và SHA-256 tra được trong `data/NGUON_DU_LIEU.json` hoặc `data/README.md`.

Hướng dẫn, ví dụ Python và danh mục nguồn đã được cập nhật theo tên mới.

### 10. Chia dữ liệu gốc thành các thư mục

Đã sắp xếp 11 tệp gốc theo vai trò. `data/goc/danh_muc_hanh_chinh/` chứa tên và mã theo mốc. Hai bảng Dorabot và HuyChuong nằm trong `data/goc/bang_chuyen_doi_cu_moi/`. Ba thư mục còn lại chứa ranh giới hành chính, địa chỉ OpenStreetMap và văn bản pháp lý.

Danh mục nguồn dùng đường dẫn tương đối từ `data/goc/`. Hướng dẫn và ví dụ đọc PBF đã được cập nhật theo cấu trúc thư mục mới.

### 11. Đặt tên tệp để dễ đọc trong thư mục

Đã đặt tên 11 tệp gốc bằng tiếng Việt có dấu và khoảng trắng. Các tên bắt đầu bằng nội dung của tệp, chẳng hạn “Bản đồ và địa chỉ Việt Nam” hoặc “Danh mục hành chính trước sáp nhập”. Nguồn và mốc dữ liệu được ghi trong tên khi cần để phân biệt.

Đã cập nhật liên kết trong hướng dẫn, ví dụ Python và đường dẫn tương đối trong danh mục nguồn. Ví dụ đọc PBF trên Windows dùng liên kết cứng tạm có tên không dấu và đã chạy thử với tệp mang tên mới.

### 12. Kiểm chứng lai lịch hai bảng đối chiếu địa giới

Đã xác minh hai đơn vị công bố, cách họ mô tả việc dựng dữ liệu và điều kiện ghi nguồn. Đã đối chiếu SHA-256 giữa bốn tệp CSV trong dự án và nội dung công bố tại hai commit GitHub, gồm hai bảng chuyển đổi và hai danh mục đi kèm của Địa Chỉ Việt. `data/NGUON_DU_LIEU.json` có URL cố định theo commit.

Dorabot có 12.216 dòng, gồm 1.646 dòng đi qua đơn vị của đợt sắp xếp trước. Địa Chỉ Việt có 10.618 dòng, trong đó 32 dòng thiếu mã cũ, và dùng văn bản có hiệu lực đến 20/09/2026. Ca Đa Kao sang Tân Định minh họa sự khác nhau về chi tiết phạm vi. Ca Bố Hạ cho thấy cần kiểm tra mốc dữ liệu trước khi lấy tên đích. Nội dung đối chứng, cách dùng và đường dẫn nguồn được ghi trong `data/README.md`.

### 13. Gộp hai bảng chuyển đổi địa giới

Đã tạo bảng `Đối chiếu địa giới cũ và mới - Bảng gộp.csv` với 12.716 dòng. Trong đó có 10.118 dòng ghép được từ hai nguồn, 2.098 dòng chỉ từ Dorabot và 500 dòng chỉ từ Địa Chỉ Việt theo quy tắc ghép. Số ghép được gồm 10.101 cặp khớp theo tên và địa giới, 12 cặp khớp qua tên danh mục cũ do nguồn cung cấp và 5 cặp huyện cũ sang đặc khu cùng tên.

Bảng gộp giữ mã địa giới, số nghị quyết, khoản và cách ghi phạm vi của từng nguồn. Mỗi bản ghi gốc xuất hiện một lần qua cột số thứ tự tương ứng. `data/NGUON_DU_LIEU.json` lưu nguồn và SHA-256 của bảng gộp. Bước ghép thử địa chỉ có tọa độ sẽ dùng bảng này và đối chiếu theo mốc cần chuyển.

### 14. Dùng bảng gộp thay hai CSV chuyển đổi riêng

Bảng gộp là CSV duy nhất trong `data/goc/bang_chuyen_doi_cu_moi/`. Hai bản nguồn Dorabot và Địa Chỉ Việt được chuyển vào `data/luu_tru/bang_chuyen_doi_cu_moi/` để các cột số bản ghi của bảng gộp tiếp tục truy được về nguồn.

Hướng dẫn và danh mục nguồn đã cập nhật đường dẫn của bảng dùng trong dự án và hai tệp lưu trữ.

### 15. Tách bảng chuyển đổi theo từng trường hợp

Đã tách 12.716 dòng của bảng gộp vào bảy CSV trong `data/phan_loai_chuyen_doi/`. Năm nhóm đã bàn lần lượt có 79, 48, 9.462, 971 và 5 dòng. Khảo sát phát hiện thêm 5 dòng đổi tên hoặc loại đơn vị cùng cấp. Còn 2.146 dòng được giữ trong bảng cần đối chiếu thêm vì đi qua đợt trước, có ghi mốc 2026 hoặc chỉ có Địa Chỉ Việt theo quy tắc ghép.

Có 441 đơn vị cũ có nhiều đích trong bảng chia. Quan hệ được xếp theo đơn vị cũ, nên Bến Nghé thuộc bảng nhập nguyên và Đa Kao thuộc bảng chia, dù cả hai cùng có đích Sài Gòn. Mỗi dòng có số bản ghi để tra về bảng gộp. Quy tắc, số liệu và ghi chú đối chiếu danh mục nằm trong [hướng dẫn dữ liệu](data/README.md).

### 16. Kiểm chứng các dòng cần đối chiếu

Đã rà 2.146 dòng của bảng 07 theo nghị quyết và danh mục của Cục Thống kê. Đã xếp 450 dòng theo các nhóm chuyển đổi trực tiếp, trong đó 448 dòng nối được với quan hệ đang có và 2 dòng bổ sung đích Hải Hòa của xã Hải Lạng và quan hệ huyện Kiên Hải thành đặc khu. Đã nhận diện 19 dòng cập nhật năm 2026 và 2 địa bàn đặc thù có căn cứ. Còn 29 dòng thiếu căn cứ để dùng.

Đã kiểm tra bước chuyển từ đơn vị trung gian đến đích năm 2025 cho 1.646 dòng lịch sử. Trong đó, 39 dòng đã kiểm chứng được cả hai bước chuyển toàn bộ theo Nghị quyết 1286. Còn 1.607 dòng cần kiểm tra bước lịch sử và phạm vi nếu có chia. Các bảng A–E và cách ghép vào nhóm 01–06 được ghi trong [hướng dẫn dữ liệu](data/README.md). Đã tạo bản giải thích từng dòng của 2.146 bản ghi trong lần rà soát, ghi địa danh cũ, đơn vị trung gian nếu có, đích năm 2025, phạm vi và căn cứ. Bản giải thích dùng số bản ghi bảng gộp để tra lại các CSV.

### 17. Bổ sung hai quan hệ vào bảng chuyển đổi đang dùng

Đã đưa xã Hải Lạng → xã Hải Hòa vào bảng 04 và huyện Kiên Hải → đặc khu Kiên Hải vào bảng 05. Bảng 04 hiện có 972 dòng. Ba đích của xã Hải Lạng là xã Hải Hòa, xã Hải Lạng và xã Ba Chẽ. Bảng 05 hiện có 6 dòng, trong đó có thể tra Kiên Hải theo tên huyện cũ.

Đã chuyển hai dòng khỏi bảng 07 đang dùng, còn 2.144 dòng. Bản chụp 2.146 dòng giữ ở thư mục lưu trữ để truy lại lượt kiểm chứng. Đã kiểm tra cả bảy bảng vẫn bao phủ đủ 12.716 bản ghi của bảng gộp, mỗi bản ghi xuất hiện một lần. [Hướng dẫn dữ liệu](data/README.md)

### 18. Đối chiếu quy mô và độ bao phủ của bộ dữ liệu

Theo hồ sơ sắp xếp, trước đợt này cả nước có **63 tỉnh/thành** và **10.035 đơn vị cấp xã**. Quyết định 19 công bố **34 đơn vị cấp tỉnh** và **3.321 đơn vị cấp xã** có hiệu lực tại mốc 01/07/2025, gồm **2.621 xã, 687 phường và 13 đặc khu**. [Số liệu trước sắp xếp trên Cổng Chính phủ](https://xaydungchinhsach.chinhphu.vn/khan-truong-hoan-thien-ho-so-sap-xep-dvhc-2-cap-bo-tri-du-kinh-phi-chi-tra-cho-nguoi-nghi-viec-119250509134859186.htm), [Quyết định 19/2025/QĐ-TTg](https://vanban.chinhphu.vn/?classid=0&docid=214409&pageid=27160), [Danh mục cấp xã của Cục Thống kê](https://www.nso.gov.vn/wp-content/uploads/2025/06/Danh-sach-va-ma-so-cac-don-vi-hanh-chinh-cap-xa.pdf)

Đã đếm lại cả bảy bảng. Tổng **12.716 dòng** gồm **10.572 dòng chuyển đổi trực tiếp** và **2.144 dòng** trong bảng 07. Số dòng của bảng 01 đến 07 lần lượt là 79, 48, 9.462, 972, 6, 5 và 2.144. Một đơn vị cũ bị chia có thể có nhiều dòng, mỗi dòng ứng với một đích.

Ở phía mới, đã so tập cặp tên đơn vị cấp xã và tỉnh/thành của các bảng trực tiếp với danh mục Cục Thống kê. Khớp đủ **3.321/3.321 đích**. Ở phía cũ, so theo tổ hợp tên tỉnh, huyện và xã/phường với danh mục cộng đồng mốc 01/03/2025, có **9.699/10.035 mục khớp** và **336 mục chưa khớp** theo cách so hiện tại. Cần phân biệt sai khác cách viết và thay đổi địa giới theo mốc trước khi kết luận phần nào còn thiếu. Hai phép so này đo ở cấp đơn vị hành chính. Số cặp địa chỉ đủ căn cứ đến thôn, đường hoặc số nhà vẫn cần đo khi ghép thử.

### 19. Chốt bộ dữ liệu chuyển đổi trực tiếp và dọn bảng cũ

Đã đếm từ 34 nghị quyết được **10.568 cặp đơn vị hành chính**, gồm 10.441 cặp sắp xếp hoặc đổi tên và 127 cặp giữ nguyên. Bốn dòng tra theo các xã cũ của huyện Kiên Hải đưa bộ trực tiếp của dự án lên **10.572 dòng**. Khi đếm theo cấp đơn vị ghi trong nghị quyết, số cặp khớp theo từng khoản. Hai địa bàn đặc thù được thống kê riêng. [34 nghị quyết cấp xã](https://xaydungchinhsach.chinhphu.vn/toan-van-34-nghi-quyet-cua-ubtvqh-ve-sap-xep-cac-don-vi-hanh-chinh-cap-xa-119250616215143373.htm)

Chốt chỉ dùng sáu bảng 01–06. Đã đưa vào Thùng rác bảng gộp 12.716 dòng, hai CSV đối chiếu nguồn lưu tại dự án, bảng 07 và bản chụp, năm bảng rà soát A–E và mẫu chuyển đổi cũ. Danh mục nguồn ghi nguồn theo commit, checksum và căn cứ văn bản cho hai quan hệ đã bổ sung. [Hướng dẫn dữ liệu](data/README.md)

### 20. Sửa tên địa danh và hoàn thiện mã đích

Đã sửa bốn tên xã cũ theo nghị quyết gồm Thẳm Dương, Tả Ngài Chồ, Đổng Xá và Nàn Xỉn. Đã sửa cấp huyện trực thuộc ở 12 dòng của Phú Mỹ và Cao Lãnh, điền thêm 14 mã cấp xã cũ có căn cứ từ danh mục đã tải. Tên trước khi sửa và nguồn kiểm chứng được ghi trong danh mục nguồn.

Đã điền mã cấp xã và mã cấp tỉnh của đích cho 452 dòng còn trống. Kiểm tra lại cho thấy đủ mã đích trên cả 10.572 dòng và 3.321 đơn vị đích. Xã Ia Mơ dùng mã 23938 theo công văn điều chỉnh của Cục Thống kê. Mã cấp xã cũ và phạm vi toàn bộ hoặc một phần cần tiếp tục đối chiếu khi xác minh từng địa danh. [Hướng dẫn dữ liệu](data/README.md)

### 21. Đối chiếu cấp huyện cũ và phạm vi chuyển

Đã tìm thấy bảng chuyển đổi do Cục Thống kê công bố. Trang không gộp ô có 10.571 dòng dữ liệu. Đã nối 10.570 dòng với dữ liệu dự án, không trùng bản ghi. Hai dòng của dự án có căn cứ trực tiếp trong nghị quyết là Hòa Thắng → Hồng Thái và huyện Kiên Hải → đặc khu Kiên Hải. Bảng của Cục có một dòng riêng về bãi bồi thuộc huyện Kim Sơn. [Bảng của Cục Thống kê](https://danhmuchanhchinh.nso.gov.vn/TAPTIN/BangChuyendoi%C4%90VHCmoi_cu_final.xlsx)

Đối chiếu cấp huyện cũ phát hiện 143 dòng khác đơn vị trực thuộc tại mốc trước 01/07/2025, cùng ba dòng khác cách viết Phú Quí và Phú Quý. Đối chiếu 34 nghị quyết phát hiện hai dòng của xã Hải Hòa bị đảo nhãn phạm vi và một dòng của xã Kỳ Lợi cần phân biệt toàn bộ diện tích với phần dân số. Tệp Cục Thống kê có mã tham chiếu cho 438 dòng đang trống mã cấp xã cũ. Đã lập báo cáo theo mã bản ghi và khoản nghị quyết.

### 22. Thay bảng chuyển đổi bằng nguồn Cục Thống kê

Đã tải và lưu tệp Excel gốc của Cục Thống kê để truy theo số dòng. Dựng lại sáu bảng 01–06 từ 10.570 dòng Excel, đứng ngoài phạm vi là dòng bãi bồi huyện Kim Sơn. Bổ sung xã Hòa Thắng → xã Hồng Thái và huyện Kiên Hải → đặc khu Kiên Hải theo nghị quyết. Tổng số giữ ở 10.572 dòng. [Excel gốc](https://danhmuchanhchinh.nso.gov.vn/TAPTIN/BangChuyendoi%C4%90VHCmoi_cu_final.xlsx), [Hướng dẫn dữ liệu](data/README.md)

Đã dùng mã và tên đơn vị trực thuộc từ Excel, đối chiếu những chỗ lệch về tên, mã và tỉnh cũ, sửa phạm vi của hai dòng Hải Hòa và phân biệt chuyển diện tích với chuyển dân số ở Kỳ Lợi. Mã xã cũ có ở 10.566 dòng cấp xã. Sáu dòng còn lại biểu diễn đơn vị cấp huyện. Kiểm tra lại cả 3.321 mã đích và sáu tệp đang dùng. Sáu bảng chuyển đổi phiên bản trước đã được đưa vào Thùng rác.

### 23. Đối chiếu danh mục với bảng chuyển đổi

Đối chiếu danh mục cũ cho thấy trùng 63 mã tỉnh, 696 mã huyện và 10.035 mã cấp xã. Sau khi chuẩn hóa cách ghi, có 9.849 mã cấp xã trùng cả tên và đơn vị trực thuộc. Còn 186 mục khác tên cấp xã hoặc cách ghi tên cấp huyện.

Danh mục mới trùng 34 tỉnh, thành phố và 3.319 trong 3.321 đơn vị cấp xã theo mã, tên và tỉnh trực thuộc. Hai mục sai trong bản danh mục cộng đồng là mã của xã Ba Chẽ (06978 thay cho 06970) và tên xã Phố Bảng (ghi Phó Bảng). [Danh sách mã cấp xã của Cục Thống kê](https://www.nso.gov.vn/wp-content/uploads/2025/06/Danh-sach-va-ma-so-cac-don-vi-hanh-chinh-cap-xa.pdf)

Hai danh mục HuyChuong cùng tập mã 34 tỉnh, thành phố và 3.321 đơn vị cấp xã, nhưng có ba mục cấp tỉnh ghi Thành phố thay cho Tỉnh và 22 mục cấp xã ghi Phường thay cho Xã khi đối chiếu với bảng mốc 01/07/2025.

Đã sửa hai lỗi được chép từ Excel vào các bảng dẫn xuất. Mã tỉnh cũ của huyện Cồn Cỏ là 45 và tên đích của hai dòng mã 24496 là Xã Ea Kly. Sáu bảng có 10.572 dòng. Nguồn kiểm chứng và giá trị trước khi sửa được ghi trong danh mục nguồn. [Danh mục Cồn Cỏ của Tổng cục Thống kê](https://portal.thongke.gov.vn/khontnn/DanhMucHC.aspx?H=471&T=45)

### 24. Bỏ hai danh mục tham khảo của HuyChuong

Đã đưa hai CSV cấp tỉnh và cấp xã của Địa Chỉ Việt (HuyChuong) vào Thùng rác vì chúng dùng các văn bản có hiệu lực đến 20/09/2026. Hướng dẫn dữ liệu và danh mục nguồn hiện liệt kê hai JSON theo mốc 01/03/2025 và 01/07/2025 trong thư mục danh mục hành chính.

### 25. Đối chiếu tên và mã theo nguồn chính thức

Đã sửa mã xã Ba Chẽ thành 06970 và tên xã Phố Bảng ở mã 00745 trong JSON sau sáp nhập. Bản hiệu chỉnh khớp cả mã, tên và tỉnh trực thuộc của 3.321 đơn vị cấp xã trong bảng chuyển đổi. Tệp ranh giới Ba Chẽ trong gói GeoJSON vẫn tra được qua mã 06978 của gói. [Quyết định 19/2025/QĐ-TTg](https://vanban.chinhphu.vn/?classid=0&docid=214409&pageid=27160)

Đã đối chiếu 186 mục lệch với bản xuất từ Cục Thống kê ở hai mốc 01/03/2025 và 30/06/2025. Cả 186 mục khớp cách viết trong JSON cũ. Hai bản xuất có 9.843 mã cấp xã và thiếu 192 mã thuộc Bắc Giang cũ. Cả 186 mục đang rà đều có trong bản xuất. Các cách viết từ danh mục lịch sử đã được ghi theo mã cấp xã trong danh mục nguồn để tra cùng cách ghi trong bảng chuyển đổi. [Cổng Danh mục hành chính](https://danhmuchanhchinh.nso.gov.vn/Default.aspx)

### 26. Đo độ chi tiết của địa chỉ OpenStreetMap và xác định cách dùng ranh giới

Đã đọc toàn bộ tệp PBF Việt Nam đang lưu trong dự án. Có **114.614 đối tượng bản đồ** mang ít nhất một thẻ địa chỉ có giá trị. Dùng tổng này làm mẫu số khi tính tỷ lệ theo mức chi tiết.

| Mức chi tiết ghi trực tiếp trong tệp | Số đối tượng | Tỷ lệ |
| --- | ---: | ---: |
| Có số nhà | 86.349 | 75,34% |
| Có cả số nhà và tên đường | 75.166 | 65,58% |
| Có số nhà, tên đường và các trường xã/phường, quận/huyện, tỉnh/thành | 21.934 | 19,14% |

Trong nhóm có số nhà và tên đường, **7.577 đối tượng** có trường tên đường bắt đầu bằng hẻm, ngõ, ngách hoặc kiệt. Toàn tệp có **106 đối tượng** gắn thẻ thôn/xóm, **473 đối tượng** gắn thẻ số căn hoặc đơn vị trong tòa nhà và **76 đối tượng** gắn thẻ tầng. Các số đếm này dựa trên đối tượng và thẻ có trong tệp. Một địa chỉ có thể xuất hiện ở cả điểm đánh dấu và hình tòa nhà. Độ phủ toàn quốc và số địa chỉ duy nhất chưa được xác định. [Cách OpenStreetMap ghi địa chỉ](https://wiki.openstreetmap.org/wiki/Key%3Aaddr)

OpenStreetMap dùng để tìm tọa độ theo địa chỉ và lấy mẫu kiểm thử. Khi bảng chuyển đổi cho một đích duy nhất, tra bảng là đủ để xác định đơn vị hành chính mới. Khi địa bàn cũ bị chia, đối chiếu tọa độ với ranh giới tại mốc 01/07/2025 để chọn đích. Số liệu hiện có đủ để bắt đầu thử nghiệm trong phạm vi bộ dữ liệu. Số mẫu dùng được cho ca chia địa bàn còn chờ ghép thử và xác minh.

### 27. Bỏ OpenStreetMap và chuyển các bảng phân loại về cùng thư mục nguồn

Đã đưa tệp PBF OpenStreetMap và CSV mẫu trích từ tệp này vào Thùng rác. Bản đầu dùng hai danh mục hành chính và sáu bảng chuyển đổi của dự án. Các địa chỉ có một đích được đổi phần xã/phường/đặc khu và tỉnh/thành, bỏ cấp huyện cũ và giữ chi tiết địa chỉ từ đầu vào. Chỉ đổi số nhà, tên đường hoặc tên thôn/tổ dân phố khi có văn bản áp dụng tại mốc dự án. Với ca chia địa bàn mà chưa đủ căn cứ, báo chưa xác định được đích. [Công văn 4168/BNV-CQĐP, mục 5](https://phuoctan.dongnai.gov.vn/vi/van-ban/detail/Cong-van-so-4168-BNV-CQDP-ngay-23-6-2025-cua-Bo-Noi-vu-huong-dan-mot-so-noi-dung-ve-sap-xep-to-chuc-bo-may-va-don-vi-hanh-chinh-123/?download=1&id=0)

Đã chuyển nguyên thư mục sáu CSV vào `data/goc/bang_chuyen_doi_cu_moi/phan_loai_chuyen_doi/`, cạnh Excel nguồn. Danh mục nguồn và hướng dẫn đọc dữ liệu dùng đường dẫn mới.

### 28. Sinh bộ kiểm thử địa chỉ cũ sạch từ cấp xã trở lên

Đã sinh 10.035 địa chỉ đầu vào từ danh mục trước sáp nhập, mỗi mã cấp xã có một chuỗi đầy đủ xã/phường/thị trấn, huyện và tỉnh/thành. Đáp án lấy tên đầy đủ từ danh mục mới và dùng các quan hệ chuyển địa bàn trong sáu bảng chuyển đổi. Bộ test gồm 9.595 ca có một địa chỉ đích và 440 ca có nhiều đích cần báo chưa xác định. Xem cách tách tệp ở mục 29.

Đã kiểm tra mỗi mã cũ xuất hiện một lần và tập ứng viên khớp toàn bộ 10.564 cặp chuyển địa bàn từ cấp xã trong nguồn đang dùng. Kết quả này xác nhận bộ ca và đáp án đã sinh. Tỷ lệ xử lý đúng của hệ thống sẽ đo khi chạy bộ test qua luồng chuẩn hóa.

### 29. Tách ca kiểm thử địa chỉ cũ theo sáu trường hợp chuyển đổi

Đã thay tệp gộp bằng sáu bộ JSONL tương ứng với các bảng 01–06. Số ca lần lượt là **79, 48, 9.462, 441, 6 và 5**, tổng cộng **10.041 ca**. Bộ 05 chứa sáu chuỗi từ cấp huyện để kiểm tra chuyển huyện cũ thành đặc khu. [Hướng dẫn bộ kiểm thử](data/README.md#dữ-liệu-kiểm-thử-địa-chỉ-cũ-sạch)

Nhóm 04 có 440 ca cần báo chưa xác định đích và một ca xã Kỳ Lợi có đích địa bàn duy nhất. Đã kiểm tra từng ca thuộc đúng bảng nguồn và toàn bộ 10.035 ca cấp xã được giữ khi tách.

### 30. Thiết kế bộ kiểm thử khôi phục địa chỉ bẩn

Tách bài kiểm thử khôi phục khỏi bài kiểm thử chuyển đổi địa giới. Đầu vào là địa chỉ bị thay đổi cách ghi. Đáp án là chuỗi sạch theo đúng mốc của địa chỉ gốc. Địa chỉ cũ được khôi phục về địa chỉ cũ sạch. Địa chỉ mới được khôi phục về địa chỉ mới sạch.

Phạm vi dự kiến có **13.356 địa chỉ cấp xã gốc**, gồm 10.035 địa chỉ cũ và 3.321 địa chỉ mới. Nếu tính cả sáu ca chuyển huyện cũ thành đặc khu thì có **13.362 ca gốc**. Sáu bộ kiểm thử chuyển đổi địa chỉ cũ đã có. Các địa chỉ mới sẽ lấy từ danh mục sau sáp nhập.

Dự kiến sinh khoảng 20 biến thể cho mỗi địa chỉ. Nhóm **01–10** dùng các quy tắc xác định như viết tắt, bỏ dấu, đổi dấu phân cách hoặc đổi thứ tự khi còn dấu hiệu nhận diện các cấp. Tiêu chí chấp nhận là **100% khôi phục đúng chuỗi sạch** trên nhóm này. Nhóm **11–20** kiểm tra các lỗi khó hơn như thiếu dấu xen kẽ, dính chữ, lỗi Telex hoặc OCR, địa chỉ nằm trong lời nhắn, câu tự đính chính và câu chứa cả địa chỉ cũ lẫn mới. Với ca có cả hai mốc, chỉ chấm khôi phục chính xác khi câu cho biết rõ cần lấy địa chỉ nào.

Khi sinh ngẫu nhiên, giữ seed để tái tạo dữ liệu, lọc trùng và đối chiếu va chạm giữa hai danh mục. Nếu cùng một chuỗi bẩn có nhiều đáp án sạch hợp lý, ghi nhận là ca mơ hồ. Các ví dụ công khai dùng để tham khảo cách người dùng ghi địa chỉ. [Nghiên cứu về chuẩn hóa địa chỉ tiếng Việt](https://ngocbh.github.io/assets/pdf/soict19.pdf) · [Tin đăng có cả địa chỉ cũ và mới](https://batdongsan.com.vn/cho-thue-sang-nhuong-cua-hang-ki-ot-duong-nguyen-truong-to-phuong-truc-bach-2/cho-mat-tien-10m-tai-gia-tot-chi-voi-180tr-kinh-doanh-moi-mo-hinh-pr44810164)

### 31. Xác định vai trò của Flash khi sinh ca khó

Dùng quy tắc cho nhóm 01–10 và các lỗi gõ có quy luật. Flash trong Antigravity có thể sinh lời nhắn, câu tự đính chính và đoạn có cả địa chỉ cũ lẫn mới. Phần mềm điền địa danh vào chỗ trống và gắn đáp án từ dữ liệu gốc. Cần đọc thử một lô nhỏ để phát hiện các câu diễn đạt tự nhiên nhưng chỉ nhầm địa chỉ cần khôi phục.

Đã thử nhận diện và điền trực tiếp ô chat bằng Windows UI Automation. Đọc được ô nhập, nhưng lệnh điền không cập nhật bản nháp nên chưa gửi được qua cách này. Thống nhất sẽ soạn prompt để người dùng tự dán vào Antigravity khi quay lại bước sinh ca khó.

### 32. Thiết kế module tách và gán nhãn thành phần địa chỉ

Đầu vào thực tế có thể chứa cả phần hành chính và phần chi tiết dưới xã/phường. Module đọc toàn bộ chuỗi rồi gán nhãn các đoạn theo vị trí. Kết quả chuyển tiếp gồm chuỗi gốc và các đoạn đã đánh dấu. Với đoạn chưa rõ vai trò, giữ các cách gán nhãn có thể có để bước tra danh mục xét cả tổ hợp xã–huyện–tỉnh hoặc xã–tỉnh.

Bản đầu cần tách được phần hành chính và bảo toàn nguyên văn phần chi tiết, gồm số nhà, hẻm/ngõ, tên đường, thôn/xóm, tổ dân phố hoặc căn hộ. Phần chi tiết được giữ khi khôi phục cách viết và khi chuyển đổi xã/tỉnh. Dùng ca giả lập có số nhà dạng `12/5B` hoặc tên đường/thôn trùng tên địa danh hành chính để kiểm tra lỗi tách. Chấm lỗi tách riêng với lỗi nhận diện hoặc chuyển đổi địa danh.

### 33. Đổi tên nhật ký và khởi tạo Git

Đổi tên tệp nhật ký thành `NHAT_KY.md`. Đã khởi tạo Git cục bộ trên nhánh `main`. Commit đầu tiên `bd18511` lưu dữ liệu, bộ ca kiểm thử và nhật ký. Dùng `.gitattributes` để Git giữ byte gốc của dữ liệu nguồn và dữ liệu kiểm thử. Đã đối chiếu SHA-256 của 19 tệp đã khai báo lúc tạo commit.

### 34. Chọn hai module con cho bước khôi phục địa chỉ

Sau khi xem dự án cũ, thống nhất thiết kế luồng mới từ bài toán, danh mục, bảng chuyển đổi và các bộ kiểm thử của dự án hiện tại. Bước khôi phục trả về địa chỉ sạch theo mốc của đầu vào. Bước chuyển đổi địa giới chạy sau khi đã khôi phục.

**Module gán nhãn và phân loại thành phần.** Thử Char-CNN + CRF trước. Char-CNN tính điểm nhãn trên từng ký tự của chuỗi gốc. CRF chọn dãy nhãn liền mạch để xác định ranh giới và vai trò của từng đoạn. Gán nhãn ngay trên chuỗi có lỗi gõ. Ví dụ, `P. Trúc Bạhc` vẫn được gán nhãn phường. Phân biệt từng thành phần dưới xã như số nhà, đường/phố, ngõ, ngách, hẻm, thôn, xóm, tổ dân phố, tòa nhà và căn hộ. Kết quả chuyển tiếp gồm chuỗi gốc, vị trí và nhãn của từng đoạn, cùng các nhãn khả dĩ ở chỗ còn nhập nhằng.

**Module khôi phục giá trị hành chính.** Dựng cây cũ tỉnh → huyện → xã và cây mới tỉnh → xã. Dùng `dict` theo tên có dấu, khóa bỏ dấu và cách viết tắt để lấy ứng viên. Dùng quy tắc tiếng Việt cho lỗi có mẫu như Telex và so gần đúng bằng Damerau–Levenshtein cho lỗi gõ. Beam Search dùng điểm khớp tên, nhãn khả dĩ và quan hệ trực thuộc trên cả hai cây để giữ các tổ hợp phù hợp nhất. Khi xác định được tổ hợp, lấy tên chuẩn từ danh mục cùng mốc và giữ nguyên từng đoạn dưới xã. Khi còn nhiều cách hiểu hợp lý, trả trạng thái mơ hồ.

Bước chuyển đổi nhận địa chỉ sạch cùng mốc. Địa chỉ cũ được tra bảng đối chiếu. Nếu đơn vị cũ có nhiều đích và thiếu căn cứ chọn, giữ tập đích có thể có. Với địa chỉ đã theo mốc mới, dùng ngay kết quả khôi phục để ghép đầu ra.

### 35. Xác định cách chấm riêng từng bước

Mỗi ca kiểm thử giữ chuỗi bẩn, vị trí và nhãn tham chiếu cho từng đoạn, cùng địa chỉ sạch mong đợi. Khi sinh lỗi trong một đoạn, giữ nhãn thành phần và tính lại vị trí của các đoạn trên chuỗi bẩn. Loại lỗi gõ được ghi riêng để phân tích. Ví dụ, `12/5B` cần được nhận đủ là số nhà, và tên `Ba Đình` ở đoạn đường phố cần được phân biệt với tên quận ở phần hành chính.

Chấm riêng module gán nhãn theo đúng vị trí và đúng nhãn. Khi đo module khôi phục giá trị hành chính, cấp nhãn tham chiếu cùng chuỗi gốc để xác định lỗi do bước tra ứng viên hay bước Beam Search chọn tổ hợp. Sau đó chạy cả hai module với đầu vào là chuỗi bẩn. Chỉ tiêu của nhóm cơ bản 01–10 là khôi phục chính xác 100%. Dùng sáu bộ ca sạch để kiểm tra riêng bước chuyển đổi.

### 36. Thiết kế hai bộ dữ liệu bẩn cho hai mục đích

Giữ bộ kiểm thử khôi phục dự kiến ở mục 30 để đo địa chỉ bẩn → địa chỉ sạch cùng thời kỳ. Dựng thêm bộ dữ liệu dành cho Char-CNN + CRF theo cùng phạm vi dạng địa chỉ cũ, mới và nhóm lỗi, với câu bẩn, mẫu diễn đạt và cách phối lỗi riêng. Các tập train, dev và test của bộ gán nhãn được chia theo địa chỉ gốc trước khi sinh lỗi. Các biến thể của cùng một địa chỉ và hai cách ghi cũ–mới đã xác định thuộc cùng một địa điểm đi chung tập. Bộ kiểm thử khôi phục phủ danh mục có thể chứa địa danh xuất hiện trong tập huấn luyện. Dùng test riêng của bộ gán nhãn để đo trên các địa chỉ gốc được giữ lại.

Dựng mẫu từ các đoạn có vai trò sẵn, lấy phần hành chính theo hai danh mục. Phần dưới xã có thể sinh theo cấu trúc thực tế của địa chỉ đô thị hoặc nông thôn, gồm số nhà, đường, ngõ/hẻm, thôn/xóm, tổ dân phố, tòa nhà và căn hộ. Làm bẩn từng đoạn rồi ghép thành câu, tính vị trí ký tự theo quy ước đầu đoạn tính từ 0 và cuối đoạn không tính vào đoạn. Mỗi mẫu lưu câu bẩn, nhãn và vị trí từng đoạn, địa chỉ sạch cùng thời kỳ và mã hành chính gốc. Ghi riêng ca nhập nhằng và kiểm tra cả nhãn chi tiết dưới xã trong lô thử.

### 37. Giữ Char-CNN + CRF và đổi cách khôi phục từ các đoạn đã gán nhãn

Đã cân nhắc PhoBERT cho gán nhãn và xếp hạng ứng viên. Quyết định giữ Char-CNN + CRF và tập trung xây bước khôi phục. Bộ khôi phục nhận câu gốc và các đoạn vẫn còn lỗi gõ. Nó sinh các mã có khả năng khớp, lấy tuyến có thật chứa các mã đó và chấm từng tuyến bằng mức khớp tên và bằng chứng từ các đoạn khác trong câu. Tuyến cũ thường gồm tỉnh, huyện và xã. Tuyến mới gồm tỉnh và xã. Có thêm tuyến cấp huyện cho sáu ca chuyển huyện cũ thành đặc khu.

Có thể lưu sẵn các tuyến hợp lệ và chấm trực tiếp để thay cách duyệt bằng Beam Search ở mục 34. Khi chọn được tuyến, lấy tên chính thức theo mã và ghép với chi tiết dưới xã từ câu gốc. Nếu bộ gán nhãn cho kết quả thiếu hoặc mâu thuẫn, dùng lại câu gốc để mở rộng tìm kiếm. Nếu còn nhiều tuyến hợp lý thì trả trạng thái mơ hồ. Bước chuyển đổi cũ–mới nhận mã cùng thời kỳ với đầu vào sau khi đã khôi phục.

Đo độ phủ ứng viên theo tỷ lệ mã đúng có trong top K, rồi đo riêng tỷ lệ mã đúng đứng đầu. Chạy một lượt với nhãn tham chiếu trên câu vẫn bẩn và một lượt với nhãn mô hình để thấy phần suy giảm do gán nhãn.

### 38. Làm rõ cách sinh ứng viên và kiểm tra dữ liệu viết tắt

Từ tên chính thức có thể tạo khóa tra dạng nguyên dấu, bỏ dấu và chuẩn hóa khoảng trắng. `dict` trả về các mã có khóa khớp chính xác. Với tên sai chính tả, phương án đầu để thử là dùng RapidFuzz so từng tên trong vùng ứng viên, chẳng hạn trong quận đã nhận diện được, rồi mở rộng vùng tìm nếu bằng chứng chưa đủ. Damerau–Levenshtein xử lý được lỗi đảo ký tự như `Trúc Bạhc`. Một Trie có tìm gần đúng là phương án khác để giới hạn các nhánh phải duyệt. Chưa triển khai và chưa đo hai phương án.

Đã kiểm tra hai JSON danh mục. Cả hai ghi `Hà Nội`, `Thành phố Hà Nội` và `ha_noi`, không có khóa viết tắt `HN`. Mục `old_name_aliases_by_ward_code` trong `data/NGUON_DU_LIEU.json` có 186 mã cấp xã cũ gắn với cách ghi tên lịch sử, chưa có bảng viết tắt địa danh. Bộ tra có thể dùng các trường khác để suy ra tuyến khi gặp chữ viết tắt. Các dạng viết tắt muốn tra trực tiếp cần nguồn hoặc quy tắc riêng. Khi sinh ca viết tắt, cần kiểm tra câu còn đủ ngữ cảnh để khôi phục một địa chỉ cụ thể.

### 39. Chốt hai bộ dữ liệu và thêm ca đối chứng sạch

Hai bộ phát triển và B cùng đo toàn bộ module khôi phục, từ câu nhập nguyên văn đến địa chỉ sạch cùng thời kỳ. Cả hai dự kiến phủ 10.035 địa chỉ gốc cấp xã cũ và 3.321 địa chỉ gốc cấp xã mới. Hai bộ dùng cùng ma trận lỗi, độ khó và nhóm thành phần dưới xã. Mẫu diễn đạt, chi tiết giả lập và cách phối lỗi của A và B được sinh riêng.

Bộ phát triển dùng để phát triển và thử hệ thống. Chia train, dev và test theo nhóm địa chỉ gốc trước khi sinh biến thể. Khi xác định được hai cách ghi cũ–mới của cùng địa điểm, xếp chúng vào cùng tập. Bộ kiểm thử chính thức giữ riêng cho lần chấm toàn module sau khi đã chốt mô hình và luật tra. Hai bộ dùng chung danh mục hành chính nên phép thử B đo trên các cách viết và mẫu chưa dùng để tinh chỉnh.

Thêm ca 00 lấy nguyên địa chỉ sạch làm đầu vào và đáp án, kể cả địa chỉ cũ. Mỗi gốc có 1 ca sạch và 20 ca bẩn. Với 13.356 gốc cấp xã, quy mô dự kiến là **280.476 ca mỗi bộ**, tổng **560.952 ca** trước khi lọc trùng và tách ca mơ hồ. Sáu bộ ca chuyển đổi sạch tiếp tục dùng để kiểm tra riêng bước đổi địa giới.

### 40. Thử sinh qua Antigravity CLI và chốt cách dùng mô hình

Đã xác nhận Antigravity CLI có model `gemini-3.8-flash-medium`. Phép thử bốn lượt song song sinh 80 khuôn trong 59 giây và ghi nhận 66.483 token. Giữ 74 khuôn sau khi loại trùng và loại các trường hợp chưa phù hợp. Lô đầu chỉ thử cách viết tắt và câu đính chính nên nhiều câu lặp cấu trúc. Lần thử sau mở rộng sang đô thị và nông thôn, gồm ca tên đường trùng tên phường và tên thôn trùng tên xã. Đã thêm ca sạch cho tám địa chỉ gốc trong lô này.

Đã thử cho `agy` tự viết một câu bẩn và tự tính nhãn. Kết quả một ca khớp cả sáu đoạn, mất 61 giây và dùng 19.268 token. Lượt thử chỉ yêu cầu khuôn và phép biến đổi cho một câu mất 16,78 giây và dùng 13.389 token. Từ đó chốt dùng `agy` để viết khuôn, chọn phép biến đổi hoặc gói lỗi được phép, và tạo lời nhắn. Chương trình điền địa chỉ, áp dụng biến đổi, ghi nhãn và lấy đáp án từ dữ liệu gốc.

Gom nhiều khuôn ngắn vào một lượt và tái sử dụng kho khuôn đã rà để giảm chi phí. Khi xây hai kho khuôn lớn, có thể chạy thử bốn luồng theo hai bộ dữ liệu và nhóm cơ bản/khó. Mỗi kho cần kiểm tra trùng câu nguyên văn và trùng cách diễn đạt sau khi che địa danh, số nhà. Các khuôn đã xem trong lô thử được để riêng khỏi bộ kiểm thử chính thức dùng chấm cuối.

### 41. Chốt ma trận 21 ca cho mỗi địa chỉ

| Ca | Hướng sinh |
| --- | --- |
| **00** | Địa chỉ sạch. Đầu ra giữ nguyên chuỗi và thời kỳ. |
| **01–10** | Lỗi cơ bản như hoa thường, mất dấu, viết tắt từ chỉ cấp, dấu phân cách, đảo thứ tự có dấu hiệu nhận diện, cách ghi biểu mẫu hoặc lời nhắn ngắn. Mục tiêu khôi phục chính xác 100%. |
| **11–13** | Ba ca tự soạn để thử đảo chữ, sót Telex và dính ranh giới trường. |
| **14–18** | Năm ca gõ bẩn dựa trên cách viết người dùng đưa. Có thể phối viết tắt, Telex, thiếu dấu, chữ lẫn số, gõ nhầm và đổi vị trí các trường. Giữ nguyên giá trị số nhà và số hẻm. Chuỗi cần còn đủ căn cứ suy ra địa chỉ. |
| **19–20** | Hai ca phủ định. Một ca loại một địa danh ghi nhầm và một ca loại cách ghi thuộc thời kỳ kia. Lời nhắn chỉ rõ địa chỉ hoặc thời kỳ cần lấy. |

Nhóm 11–20 phân bổ dự kiến 3 ca vừa, 4 ca khó và 3 ca rất khó. Ba ví dụ người dùng đưa được dùng để căn kiểu gõ. Một ví dụ là `Taan Dinh, so 24 hemr 8 HCM quan 1`. Ca nhiều lỗi cần mô phỏng cách người dùng mất dấu, gõ nhầm hoặc tự rút gọn trường trong câu. Khi phần dưới xã chỉ có số nhà và hẻm, đáp án phục hồi hai chi tiết đó cùng phần hành chính. Với ca thiếu căn cứ chọn một địa chỉ, ghi nhận trạng thái mơ hồ.

Mỗi dòng JSONL dự kiến gồm câu nguyên văn, nhãn từng đoạn trên câu, địa chỉ sạch cùng thời kỳ và mã hành chính gốc. Vị trí ký tự lưu theo `[start, end)`, bắt đầu từ 0. Chương trình chuyển nhãn đoạn sang BIO khi tạo đầu vào huấn luyện Char-CNN + CRF. Câu có nhiều địa danh lưu nhãn của từng đoạn và vai trò như đích, địa danh ghi nhầm hoặc cách ghi ở thời kỳ kia.

### 42. Duyệt mẫu đầy đủ cho một địa chỉ gốc

Đã thử đủ 21 ca trên một địa chỉ theo danh mục cũ của phường Tân Định, quận 1, thành phố Hồ Chí Minh, mã phường `26734`. Số nhà, hẻm và tên đường là chi tiết giả lập. Giữ tên đường trong toàn bộ lô để cùng một địa chỉ sạch có thể làm đáp án cho 21 câu. Điều này cũng cho phép kiểm tra ca tên đường trùng tên phường.

`agy` tạo 17 khuôn trong một lượt. Ca sạch 00 do chương trình tạo và ba ca 11–13 được tự soạn. Lượt `agy` mất khoảng 36 giây và ghi nhận **17.912 token**. Đã kiểm tra đủ 21 câu, 129 đoạn nhãn và mã của các địa danh đích hoặc bị loại. Bản để đọc và duyệt là `mau-21-ca-agy-de-duyet.md` trong thư mục `outputs` của cuộc trò chuyện. Kết quả hiện tại xác nhận dữ liệu và nhãn tham chiếu. Chỉ tiêu khôi phục sẽ được đo khi chạy module.

### 43. Đưa bộ sinh vào dự án và sinh đủ hai bộ

Đã đưa bộ sinh, trình lọc khuôn, trình gọi `agy` theo lô và trình kiểm tra vào `scripts/`. Bốn lượt song song bằng `gemini-3.8-flash-medium` ghi nhận tổng **91.774 token**. Kho sau rà có 150 khuôn từ `agy` và 78 khuôn cục bộ. Dùng khuôn cục bộ cho ca phủ định giữa hai thời kỳ để thể hiện rõ thời kỳ cần giữ và thời kỳ bị loại. Đã sinh thử trên 80 địa chỉ gốc mỗi bộ, gồm cả địa chỉ cũ và mới, trước khi chạy đủ danh mục.

Kết quả đặt ở `data/du_lieu_khoi_phuc/bo_du_lieu/` dưới dạng JSONL UTF-8 nén gzip. A có 223.041 dòng train, 30.198 dòng dev và 27.237 dòng test. B có 280.476 dòng đánh giá. Cả hai bộ có đủ 10.035 mã cấp xã cũ và 3.321 mã cấp xã mới, mỗi mã có 21 ca. Bốn tệp dữ liệu khoảng 41,5 MB. Bộ kiểm thử chính thức được giữ riêng để kiểm thử sau khi chốt mô hình và luật tra. [Hướng dẫn đọc và sinh lại](data/du_lieu_khoi_phuc/README.md)

### 44. Kiểm tra toàn bộ dữ liệu đã sinh

Đã mở lại cả bốn tệp và kiểm tra **560.952 dòng**, **2.486.742 đoạn nhãn**, mã và cấp hành chính, nguyên giá trị chi tiết dưới xã, địa chỉ sạch và phân nhóm train/dev/test. Mỗi mã có đủ 21 ca. Hai bộ có cùng phân bố 19 bố cục dưới xã và cùng tập 32 loại nhãn. Không có câu trùng nguyên văn trong hoặc giữa A và B.

Đã đánh dấu **860 ca mơ hồ** do nhiều tuyến có cùng chữ hành chính sau luật làm bẩn, gồm 412 ca ở A và 448 ca ở B. Các dòng này giữ mã ứng viên và để địa chỉ sạch là `null` để chấm riêng. Cùng một bộ có 10.790 ca 16 rút gọn được tên xã/phường theo ngữ cảnh tuyến cha. Những mã không có dạng rút gọn phù hợp vẫn giữ đủ thông tin tên và thử viết tắt ở cấp hoặc tỉnh/thành. Đã lưu thống kê, kích thước và SHA-256 từng tệp trong `THONG_KE.json`. Các con số xác nhận dữ liệu tham chiếu. Điểm khôi phục sẽ đo khi có module.

### 45. Cấu hình so sánh hai mô hình bằng 3-fold

Tạo phiên bản bộ phát triển trong `data/du_lieu_khoi_phuc/kfold`. Ba fold có lần lượt 84.147, 84.126 và 84.147 câu. Tập test cuối có 28.056 câu. Giữ 21 ca của mỗi gốc và toàn bộ nhóm liên kết cũ–mới trong cùng phân vùng. Hai ca phủ định lấy địa danh cấp xã trong phân vùng của câu. Cả bốn phân vùng có đủ 32 loại nhãn và lần lượt có 4, 4, 3 và 2 gốc đặc khu.

Trainer chạy ba lượt cho mỗi mô hình và lưu checkpoint theo mô hình, fold và epoch. So sánh bằng F1 đoạn trung bình, độ lệch chuẩn qua ba fold và tỷ lệ đúng cả câu. Lượt cuối của mô hình được chọn dùng cả ba fold với số epoch lấy từ trung vị CV rồi chấm tập kiểm tra nội bộ của bộ phát triển. [Cấu hình Colab](notebooks/colab/README.md)

### 46. Chạy Char-CNN + CRF trên Colab và PhoBERT trên Kaggle

Chạy đủ ba fold của Char-CNN + CRF trên Colab T4 và lưu checkpoint từng epoch vào Drive. Lần gắn Drive đầu báo lỗi. Lần chạy lại đã xác minh kết nối và ghi được checkpoint. Sau khi Kaggle cấp GPU, chạy PhoBERT 3-fold bằng tokenizer chính thức đã sửa lỗi chỉ số từ điển. Hai lượt dùng cùng cách chia bộ phát triển. Giai đoạn này đo gán nhãn đoạn trên validation.

### 47. Rà các ca khó và cách chấm câu phủ định

Đã xem đủ 21 phiên bản cùng vị trí nhãn của hai gốc `A-cu-00946` (xã Phương Độ) và `A-cu-14332` (phường Bích Đào). Mẫu Bích Đào có số nhà, ngõ, ngách và tên đường trùng tên phường. Cả 21 câu vẫn giữ nguyên chuỗi tên đường và các giá trị số nhà, ngõ, ngách. Một số ca khó còn giữ trật tự trường dễ đoán. Hai khuôn phủ định thường nêu trực tiếp đoạn cần loại. Các quan sát này là căn cứ để rà tiếp độ khó của bộ sinh.

Ca 19 và 20 có nhãn vai trò đích và bị loại trong dữ liệu. Trainer hiện dùng loại và vị trí đoạn để tạo BIO. Vì thế, điểm gán nhãn cao ở hai ca này xác nhận khả năng tìm đúng đoạn, còn tỷ lệ chọn đúng địa chỉ đích cần đo riêng ở bước khôi phục.

### 48. Dừng lượt PhoBERT đầu và chẩn đoán lỗi giải mã

Ở fold 1, loss train giảm từ `0,1899` xuống `0,0134` giữa epoch 1 và 2, trong khi F1 validation giảm từ 87,01% xuống 84,79%. Số đoạn dự đoán tăng 20.101 và số đoạn đúng tăng 233. Đã dừng lượt Kaggle và tải checkpoint của cả hai epoch về để kiểm tra. [Lượt PhoBERT ban đầu](https://www.kaggle.com/code/annghong/nlp-dia-chi-phobert-3fold-v1)

Trên 1.680 câu validation lấy từ 80 gốc, checkpoint epoch 2 có 843 đoạn sai do tách vụn và 602 đoạn sai do thừa khoảng trắng ở biên. Ví dụ, `đường Ánh Dương` có lúc bị tách thành `đường Ánh` và `Dương`. Viterbi tìm chuỗi BIO hợp lệ từ điểm PhoBERT, với chuyển tiếp cố định. Sau đó cắt khoảng trắng ở đầu và cuối đoạn. Dùng cùng checkpoint, hai bước đưa F1 mẫu đầu từ 84,13% lên 100%. Trên 1.680 câu của 80 gốc khác thuộc cùng fold, F1 tăng từ 84,39% lên 99,97% và đúng hết nhãn ở 1.679/1.680 câu. Chưa chấm lại đủ 84.147 câu của fold 1.

### 49. Cập nhật PhoBERT với Viterbi và gửi lại Kaggle

Đã đưa giải mã BIO bằng Viterbi vào `gan_nhan/network.py`, cắt khoảng trắng ở biên khi chấm PhoBERT và thêm lệnh chấm lại checkpoint. Phần huấn luyện vẫn dùng cross-entropy theo ký tự. Đã kiểm thử nạp và chấm trên CPU với checkpoint gốc. Kế hoạch là chấm lại hai epoch của fold 1, rồi chạy hai epoch cho mỗi fold 2 và 3 với lịch learning rate có cùng mốc như lượt đầu. Notebook phân mỗi fold một GPU nếu Kaggle cấp đủ hai T4.

Kaggle không gắn trực tiếp output của lượt đã dừng, nên đã tạo dataset riêng tư chứa hai checkpoint và các fold cần đối chiếu. Phiên gửi thử thiếu nguồn checkpoint đã dừng. Phiên bản 2 có đủ đầu vào và đang `QUEUED` tại thời điểm cập nhật. [Lượt PhoBERT với Viterbi](https://www.kaggle.com/code/annghong/nlp-dia-chi-phobert-3fold-viterbi)

### 50. Lưu checkpoint Char-CNN + CRF để dùng trước

Char-CNN + CRF hoàn tất cả ba fold trên Colab. F1 gán nhãn trung bình đạt 99,87% và tỷ lệ đúng toàn câu trung bình đạt 99,49% trên validation. Ca 15 và 17 chiếm phần lớn câu sai. Nhãn đặc khu tìm đúng 187/278 đoạn tham chiếu. Lượt chấm tập kiểm tra nội bộ của bộ phát triển cuối chưa thực hiện.

Đã lưu checkpoint tốt nhất và báo cáo của từng fold tại [models/gan_nhan/char_cnn_crf_3fold](models/gan_nhan/char_cnn_crf_3fold/). Dùng tạm `dang_dung.pt` từ fold 3, epoch 5, vì có F1 validation cao nhất trong ba lượt. Nạp cả ba checkpoint trên CPU và chạy thử 21 câu validation mỗi fold.

### 51. Đối chiếu sơ đồ kiến trúc và hiện trạng mã nguồn

Bước khôi phục trả địa chỉ sạch cùng thời kỳ, kèm mã hành chính. Char-CNN + CRF đọc cả câu và gán nhãn các đoạn. Bộ tra nhận câu gốc và các đoạn đã gán nhãn, sinh ứng viên từ hai danh mục, rồi chọn tuyến theo mức khớp tên, ngữ cảnh và quan hệ trực thuộc. Cần xử lý vai trò trong câu có nhiều địa danh trước khi chọn tuyến. Phương án tìm gần đúng và xếp hạng tuyến sẽ được đo trước khi chọn cách triển khai.

Sau khôi phục, tuyến cũ đi qua bảng chuyển đổi và tuyến mới có thể dùng ngay. Kết quả ghép tuyến hành chính mới với chi tiết dưới xã của địa chỉ đích. Khi thiếu căn cứ chọn một tuyến hoặc một đích chuyển đổi, trả các ứng viên còn hợp lý.

```mermaid
flowchart TD
    A["Địa chỉ đầu vào cũ hoặc mới"]
    subgraph R["Khôi phục địa chỉ"]
        B["Char-CNN + CRF gán nhãn đoạn"]
        C["Sinh ứng viên và chọn tuyến hành chính"]
        B -->|"Câu gốc và các đoạn đã gán nhãn"| C
    end
    D["Hai danh mục hành chính cũ và mới"]
    E["Địa chỉ sạch cùng thời kỳ và mã hành chính"]
    F{"Mốc của tuyến"}
    G["Tra bảng chuyển đổi bằng mã cũ"]
    H["Địa chỉ chuẩn sau sáp nhập"]
    I["Trả các ứng viên còn hợp lý"]
    A --> B
    D -.-> C
    C -->|"Chọn được tuyến"| E
    C -->|"Còn mơ hồ"| I
    E --> F
    F -->|"Cũ"| G
    F -->|"Mới"| H
    G -->|"Xác định được đích mới"| H
    G -->|"Nhiều đích, thiếu căn cứ"| I
```

Mã hiện có gồm mô hình, trainer và checkpoint gán nhãn. Cần nối thành đường chạy suy luận từ một chuỗi địa chỉ qua gán nhãn, tra tuyến và chuyển đổi.

### 52. Chốt Beam Search trên hai cây và năm bộ chấm riêng

Sơ đồ dưới đây mô tả kiến trúc hiện tại. Sơ đồ ở mục 51 ghi lại phương án đã thảo luận trước khi chốt thiết kế này.

Char-CNN + CRF đọc câu và trả các đoạn nguyên văn kèm nhãn. Với câu có nhiều địa danh, bước xác định các đoạn thuộc địa chỉ đích cần được triển khai riêng. Hai beam khởi tạo từ gốc của hai cây danh mục. Cây cũ đi theo **tỉnh → huyện → xã**, cây mới đi theo **tỉnh → xã**.

Ở mỗi tầng, Beam Search lấy toàn bộ con trực tiếp của từng nút cha còn trong beam. Bộ chấm của đúng cây và cấp so đoạn chữ đã gán nhãn với tên chính thức của từng nút con, rồi trả mã và điểm. Beam Search dùng điểm đó để chọn các nhánh giữ lại trong từng cây. Ví dụ, ở cấp huyện, nếu beam cũ đang giữ hai tỉnh thì bộ chấm huyện cũ chấm riêng danh sách con của từng tỉnh đang giữ.

Chốt **ba bộ chấm cho cây cũ** và **hai bộ chấm cho cây mới**. Trong mỗi cây, bộ chấm của một cấp dùng chung cho các nút cha ở cấp tương ứng. Khi train, lấy nút cha đúng từ nhãn và danh mục. Khi chạy, lấy nút cha từ beam. Phương án huấn luyện đang xem xét là Char-CNN chấm cặp đoạn chữ và tên chính thức, rồi tính softmax trên các nút con của cùng một cha.

Nếu xác định địa chỉ đích có thành phần cấp huyện, dừng beam mới. Với giả định đầu vào đủ thành phần, khi xác nhận tuyến mới đầy đủ và phần hành chính của địa chỉ đích gồm tỉnh và xã, dừng beam cũ. Tuyến cũ đã khôi phục đi qua bảng chuyển đổi. Tuyến mới dùng thẳng để ghép với chi tiết dưới xã của địa chỉ đích.

```mermaid
flowchart TD
    A["Địa chỉ đầu vào"] --> B["Char-CNN + CRF<br/>Gán nhãn đoạn nguyên văn"]
    B --> C["Xác định đoạn thuộc địa chỉ đích"]

    subgraph OLD["Cây trước sáp nhập"]
        OD["Danh mục cũ"]
        OB["Beam cũ<br/>Tỉnh → huyện → xã"]
        OS["Ba bộ chấm riêng<br/>Tỉnh cũ · Huyện cũ · Xã cũ"]
        OD -->|"Con trực tiếp"| OB
        OB -->|"Đoạn chữ và tên con"| OS
        OS -->|"Mã con và điểm"| OB
    end

    subgraph NEW["Cây sau sáp nhập"]
        ND["Danh mục mới"]
        NB["Beam mới<br/>Tỉnh → xã"]
        NS["Hai bộ chấm riêng<br/>Tỉnh mới · Xã mới"]
        ND -->|"Con trực tiếp"| NB
        NB -->|"Đoạn chữ và tên con"| NS
        NS -->|"Mã con và điểm"| NB
    end

    C -->|"Khởi tạo beam cũ"| OB
    C -->|"Khởi tạo beam mới"| NB
    OB --> S{"Chọn tuyến theo cấu trúc đích"}
    NB --> S

    S -->|"Tuyến cũ"| M["Tra bảng chuyển đổi theo mã cũ"]
    S -->|"Tuyến mới"| G["Ghép tuyến mới<br/>với chi tiết dưới xã"]
    M -->|"Một đích xác định"| G
    G --> O["Địa chỉ chuẩn sau sáp nhập"]
    S -->|"Còn nhiều tuyến phù hợp"| U["Trả các ứng viên còn phù hợp"]
    M -->|"Còn nhiều đích phù hợp"| U
```

### 53. Tạo và kiểm tra năm bộ dữ liệu chấm hành chính

Đã trích toàn bộ 21 phiên bản từ nhãn gốc của bộ phát triển phiên bản 3-fold. Mỗi địa chỉ cũ góp một mẫu cho từng cấp tỉnh, huyện và xã. Mỗi địa chỉ mới góp một mẫu cho từng cấp tỉnh và xã. Ở ca 19 và 20, chỉ lấy các đoạn có vai trò địa chỉ đích.

| Bộ dữ liệu | Fold 1 | Fold 2 | Fold 3 | Test | Tổng |
|---|---:|---:|---:|---:|---:|
| Tỉnh cũ | 63.147 | 63.189 | 63.273 | 21.126 | 210.735 |
| Huyện cũ | 63.147 | 63.189 | 63.273 | 21.126 | 210.735 |
| Xã cũ | 63.147 | 63.189 | 63.273 | 21.126 | 210.735 |
| Tỉnh mới | 21.000 | 20.937 | 20.874 | 6.930 | 69.741 |
| Xã mới | 21.000 | 20.937 | 20.874 | 6.930 | 69.741 |
| **Tổng** | **231.441** | **231.441** | **231.567** | **77.238** | **771.687** |

Đã đọc lại 20 tệp JSONL nén gzip và đối chiếu từng dòng với đoạn nhãn, mã đáp án và quan hệ cha–con trong đúng danh mục. Mỗi mẫu giữ nguyên `text`, mã đáp án `ma`, mã cha `ma_cha`, cây, cấp và phân vùng gốc. Cấp tỉnh biểu diễn cha là gốc cây bằng `null`. [Hướng dẫn đọc dữ liệu và sinh lại](data/du_lieu_khoi_phuc/cham_hanh_chinh/README.md)

Fold và test giữ nguyên cách chia theo địa chỉ gốc của A. Tính theo tổ hợp duy nhất `(ma_cha, text, ma)`, có 449/449 tổ hợp tỉnh cũ, 2.067/2.158 tổ hợp huyện cũ và 254/255 tổ hợp tỉnh mới trong test đã xuất hiện trong ba fold. Khi đánh giá khả năng tổng quát hóa theo từng cấp, cần tách kết quả của cách viết đã gặp và cách viết chưa gặp trong phần huấn luyện. Cũng đã ghi nhận 172 cặp `(ma_cha, text)` ở cấp xã cũ và 41 cặp ở cấp xã mới có hơn một mã đáp án. Các dòng được giữ để bảo toàn đủ 21 phiên bản. [Thống kê từng tệp](data/du_lieu_khoi_phuc/cham_hanh_chinh/THONG_KE.json)

### 54. Huấn luyện và lưu năm bộ chấm hành chính

Đã huấn luyện 3-fold trên Colab cho tỉnh, huyện, xã của cây cũ và tỉnh, xã của cây mới. Lưu trọng số và kết quả từng fold. Luồng khôi phục dùng năm checkpoint fold 3. Mỗi bộ chấm nhận đoạn chữ của cấp tương ứng và danh sách con trực tiếp của node cha trên cây. [Kết quả kiểm chứng chéo](models/cham_hanh_chinh/char_cnn_3fold/cv-all-all.json)

### 55. Tổ chức lại mã nguồn và nối luồng xử lý

Mã suy luận nằm trong `src/chuan_hoa_dia_chi/`, mã huấn luyện trong `training/`, mã chuẩn bị và đánh giá dữ liệu trong `scripts/`. Đổi tên hai bộ dữ liệu thành **phát triển** và **kiểm thử chính thức**. Luồng khôi phục trả địa chỉ sạch cùng thời kỳ và mã tuyến. Bước chuẩn hóa tra bảng chuyển đổi từ mã tuyến rồi ghép với phần chi tiết dưới xã.

Khi cấp đúng mã, bước chuẩn hóa khớp cả **10.041/10.041** ca chuyển đổi cũ trong sáu bộ kiểm thử và xác nhận **3.321/3.321** mã xã mới đã chuẩn. Trên phân vùng kiểm tra nội bộ 3-fold của bộ phát triển, khôi phục khớp nguyên địa chỉ **27.693/28.005** câu có đáp án duy nhất (**98,89%**). Lượt chạy đến địa chỉ sau chuyển đổi khớp **27.702/28.056** câu (**98,74%**), tính cả trạng thái và tập đích nếu đáp án có nhiều đích. [Khôi phục nội bộ](reports/khoi_phuc/phat_trien/test.json) · [Chuẩn hóa nội bộ](reports/chuan_hoa/phat_trien/test.json)

### 56. Chạy tập kiểm thử chính thức với Char-CNN + CRF

Tập có **280.476 câu**, gồm **280.028 câu có một đáp án** và **448 câu mơ hồ**. Với đầu vào nguyên văn, pipeline khớp **212.428/280.028** địa chỉ sạch (**75,86%**). Nhóm cơ bản 01–10 đạt **86,01%**, riêng ca 10 đúng **4/13.356**. Hai ca phủ định 19–20 đúng **0/26.712**. Ca 03 có lỗi gộp xã với huyện khi dùng dấu gạch chéo. Ca 10 có lỗi gán nhãn địa danh vào lời dặn giao hàng. [Báo cáo Char-CNN + CRF](reports/khoi_phuc/kiem_thu_chinh_thuc/kiem_thu_chinh_thuc.json)

### 57. Đối chiếu PhoBERT + Viterbi trong cùng pipeline khôi phục

Lượt huấn luyện PhoBERT + Viterbi trên Kaggle đã hoàn tất. Dùng checkpoint fold 3, epoch 2 để gán nhãn trên Colab T4 với FP16. Giữ cùng bộ chọn đích, năm bộ chấm và Beam Search độ rộng 4. Khớp **233.526/280.028** địa chỉ sạch (**83,39%**), thêm **21.098 câu** so với lượt dùng Char-CNN. Nhóm 11–18 tăng từ **79,14%** lên **95,58%**. Ca 10 đúng **1/13.356**, hai ca phủ định vẫn đúng **0/26.712**. [Báo cáo PhoBERT + Viterbi](reports/khoi_phuc/kiem_thu_chinh_thuc/phobert_viterbi.json)

### 58. Tách tập kiểm thử chính thức để chấm từng bước

Giữ `danh_gia.jsonl.gz` làm tệp gốc để chạy toàn luồng. Hai tệp mới cùng giữ **280.476 câu**, cùng thứ tự và cùng `id`. Đã đối chiếu toàn bộ bản ghi và kiểm tra SHA-256 của tệp gốc.

| Tệp | Dùng để chấm |
|---|---|
| `theo_buoc/gan_nhan.jsonl.gz` | Vị trí bắt đầu, vị trí kết thúc và loại của từng đoạn trong câu. |
| `theo_buoc/danh_gia_sau_gan_nhan.jsonl.gz` | Chọn đoạn đích, chấm ứng viên hành chính, Beam Search và chi tiết dưới xã. Giữ vai trò đoạn, mã tuyến, đáp án sạch và các mã ứng viên mơ hồ. Chi tiết dưới xã lấy từ ca sạch 00 của cùng địa chỉ gốc. |

[Hướng dẫn đọc dữ liệu và chạy theo bước](data/du_lieu_khoi_phuc/README.md)

### 59. Chấm riêng gán nhãn trên cả hai mô hình

Char-CNN + CRF chạy trên CPU. PhoBERT + Viterbi chạy trên Colab T4 với FP16. Một đoạn chỉ được tính đúng khi khớp cả hai vị trí biên và loại nhãn. F1 tổng hợp số đoạn đúng, thừa và thiếu trên toàn tập. Khi chấm khớp cả câu, chỉ cần thừa, thiếu hoặc sai một đoạn là câu bị tính sai.

| Chỉ số trên 280.476 câu | Char-CNN + CRF | PhoBERT + Viterbi |
|---|---:|---:|
| F1 theo đoạn | 95,93% | 98,16% |
| Khớp toàn bộ nhãn trong câu | 219.664 · 78,32% | 256.582 · 91,48% |
| Khớp toàn bộ nhãn hành chính | 79,54% | 93,41% |
| Khớp toàn bộ nhãn dưới xã | 97,81% | 96,72% |

Ca 10 có **0/13.356** câu khớp toàn bộ nhãn ở cả hai mô hình. PhoBERT khớp **13.356/13.356** câu ở ca 20, gồm cả đoạn thuộc địa chỉ đích và địa danh bị phủ định. Lưu dự đoán theo `id` và kiểm tra lại chỉ số từ tất cả các dòng dự đoán. [Báo cáo và dự đoán gán nhãn](reports/gan_nhan/kiem_thu_chinh_thuc/)

### 60. Chạy đối chứng các bước sau gán nhãn

Chạy đủ 280.476 câu với hai tệp dự đoán đã lưu và hai lượt đối chứng. Tỷ lệ dưới đây dùng **280.028 câu có đáp án duy nhất**. Kết quả khi dùng dự đoán của từng mô hình khớp với hai báo cáo khôi phục trên tệp gốc.

| Đầu vào khôi phục | Tuyến hành chính Top 1 | Khớp nguyên địa chỉ |
|---|---:|---:|
| Nhãn Char-CNN + CRF | 76,56% | 75,86% |
| Nhãn PhoBERT + Viterbi | 84,51% | 83,39% |
| Vị trí và loại nhãn chuẩn, bộ chọn vẫn tự chọn đích | 90,08% | 89,42% |
| Các đoạn đích được chọn theo đáp án, giữ nguyên chữ đầu vào | 99,62% | 98,96% |

Ở lượt nhãn chuẩn, bộ chọn vẫn sai cả **26.712 câu phủ định**. Ví dụ, cả `xã Nam Sơn` và `xã Hồng Kỳ` đều được gán đúng nhãn xã, nhưng bộ chọn giữ cả hai trong câu có `đừng nhầm với xã Hồng Kỳ`. Khi đi thẳng từ các đoạn đích tham chiếu sang tra tuyến và xử lý chi tiết dưới xã, **26.712/26.712** câu phủ định khôi phục đúng.

Ở lượt đã biết đoạn đích, còn **1.063 câu sai tuyến**. Trong đó, **1.017** tuyến đúng còn trong Top 4 nhưng đứng dưới tuyến được chọn, **35** xã đúng rơi ngoài Top 4 dưới đúng cha, và **11** tuyến bị cắt giữa chừng. Có thêm **1.853 câu đúng tuyến nhưng sai chi tiết dưới xã**, như `aaps 13` bị sửa thành `ấp aaps 13` thay vì `ấp 13`. Riêng ca sạch 00 khớp **13.356/13.356** khi cấp đoạn đích chuẩn.

Khi cấp đúng đoạn chữ và đúng node cha, Top 1 của năm bộ chấm đạt **100% ở hai cấp tỉnh**, **99,98% ở huyện cũ**, **99,70% ở xã cũ** và **99,45% ở xã mới**. Hệ thống báo đúng trạng thái mơ hồ ở **0/448** câu, dù lượt cấp đoạn đích chuẩn giữ đủ ứng viên ở **446/448** câu. [Báo cáo đối chứng theo từng bước](reports/khoi_phuc/kiem_thu_chinh_thuc/danh_gia_sau_gan_nhan.json)

## Việc tiếp theo

1. **Xử lý chọn địa chỉ đích.** Đo riêng câu phủ định và đính chính với nhãn chuẩn. Kiểm tra cụm phủ định, phạm vi tác động và trường hợp câu chứa cả địa chỉ cũ lẫn mới.
2. **Rà lỗi gán nhãn ca 10 và lỗi dưới xã.** Tách lỗi nhận nhầm lời dặn khỏi lỗi sửa giá trị như `aaps 13`. Dùng các ca phát triển để thử thay đổi, rồi chấm lại theo bước trên tập kiểm thử chính thức.
3. **Kiểm tra xếp hạng tuyến và báo mơ hồ.** Rà các câu mà tuyến đúng còn trong beam nhưng thua điểm, đồng thời đo riêng tỷ lệ trả đúng trạng thái và đủ ứng viên. Sau khi chốt thay đổi, chạy lại từ câu gốc qua khôi phục và chuyển đổi sang địa chỉ sau sáp nhập.
