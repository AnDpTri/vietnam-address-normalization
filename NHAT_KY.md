# Nhật ký dự án chuẩn hóa địa chỉ tiếng Việt

Thêm các mốc làm việc vào nhật ký theo thứ tự. Khi có kết luận hoặc quyết định mới, cập nhật cả trạng thái hiện tại và việc tiếp theo.

## Trạng thái hiện tại

**Giai đoạn** · Đã chuẩn bị bộ kiểm thử chuyển đổi địa chỉ cũ sạch. Đang thiết kế bộ kiểm thử khôi phục địa chỉ nhập sai ở cả hai mốc và module tách phần hành chính khỏi chi tiết địa chỉ.

**Kết quả hiện có** · Hai danh mục chứa **10.035 mã cấp xã cũ** và **3.321 mã cấp xã mới** đã nối với bảng chuyển đổi. Sáu bảng dẫn xuất có **10.572 dòng** và được đặt cạnh Excel nguồn. Phần số nhà, đường, thôn/xóm và tổ dân phố lấy từ địa chỉ đầu vào. Đã tách ca kiểm thử địa chỉ cũ sạch thành sáu bộ theo bảng chuyển đổi, gồm 10.035 ca cấp xã và sáu ca cấp huyện.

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
| Một đơn vị cũ bị chia cho nhiều đơn vị mới | Phường Đa Kao cũ → phường Sài Gòn hoặc phường Tân Định. Phường Sài Gòn mới đồng thời nhận toàn bộ Bến Nghé và một phần Nguyễn Thái Bình, nên trên cùng khu vực có thể xảy ra cả chia lẫn nhập. [Nghị quyết 1685, khoản 1–3](https://xaydungchinhsach.chinhphu.vn/toan-van-nghi-quyet-so-1685-nq-ubtvqh15-sap-xep-cac-dvhc-cap-xa-cua-thanh-pho-chi-minh-nam-2025-119250616211341304.htm) |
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

## Việc tiếp theo

1. **Làm rõ cách tách thành phần.** Chốt dạng dữ liệu module trả về và cách dùng chuỗi gốc tại bước tra cứu. Dựng ca kiểm thử có phần dưới xã để kiểm tra tách và giữ nguyên chi tiết.
2. **Chuẩn bị bộ kiểm thử khôi phục.** Sinh đầu vào sạch theo địa giới mới từ danh mục, chốt cách tạo 10 ca cơ bản và tiêu chí xử lý ca mơ hồ ở cả hai mốc.
3. **Thử sinh ca khó.** Soạn prompt để dán vào Antigravity khi triển khai bước này, rồi duyệt một lô nhỏ trước khi sinh hàng loạt.
4. **Đo kết quả từng bước.** Dùng bộ ca để chấm khả năng tách, khôi phục và chuyển đổi. Với ca chuyển đổi có nhiều đích, đối chiếu trạng thái và tập đích có thể có.
