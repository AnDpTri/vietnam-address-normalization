# Huấn luyện gán nhãn địa chỉ bằng 3-fold

Notebook [Train-3-fold-gan-nhan-dia-chi-Colab.ipynb](Train-3-fold-gan-nhan-dia-chi-Colab.ipynb) dùng GPU T4. Gói đầu vào gồm mã huấn luyện và bốn phân vùng của bộ phát triển. Cấu hình mặc định so sánh Char-CNN + CRF (6 epoch, batch 64) và PhoBERT (3 epoch, batch 16, tích lũy gradient 2 batch) với seed 42.

| Phân vùng | Gốc | Câu | Gốc đặc khu |
|---|---:|---:|---:|
| fold_1 | 4.007 | 84.147 | 4 |
| fold_2 | 4.006 | 84.126 | 4 |
| fold_3 | 4.007 | 84.147 | 3 |
| test | 1.336 | 28.056 | 2 |

Ba lượt CV dùng lần lượt `fold_1`, `fold_2` và `fold_3` làm validation. Mỗi lượt huấn luyện lại từ đầu trên hai fold kia. Mỗi nhóm chuyển đổi cũ–mới đi chung một phân vùng. Từng phân vùng có đủ 32 loại nhãn. Tất cả mã cấp xã có nhãn, kể cả địa danh bị phủ định, thuộc phân vùng của câu. Tên tỉnh, huyện và tên trùng ở các mã xã khác nhau có thể xuất hiện ở nhiều fold.

Với gói đã dùng ở lượt trước, trong Colab, gói `nlp-dia-chi-a-3fold.zip` và notebook nằm dưới `MyDrive/Colab Notebooks/NLP dia chi - 3-fold`. Chọn `GIAI_DOAN = "cv"`, một mô hình hoặc `both`, rồi chạy tất cả các ô. Colab có thể yêu cầu cấp quyền truy cập Drive. Có thể chọn một fold để chạy riêng. Kết quả và checkpoint lưu theo mô hình và fold trong thư mục `ket_qua`. Chạy lại cùng cấu hình sẽ tiếp tục từ epoch đã lưu và bỏ qua lượt đã xong.

`cv.json` ghi F1 theo đoạn khớp vị trí và loại nhãn, độ lệch chuẩn qua ba fold, tỷ lệ đúng toàn câu và số liệu nhãn đặc khu. Với `both`, `so_sanh_cv.json` ghi kết quả hai mô hình khi cả sáu lượt hoàn tất. Sau khi chọn một mô hình, đặt `GIAI_DOAN = "final"`. Số epoch lấy trung vị của ba epoch tốt nhất trong CV. Trainer học trên toàn bộ ba fold, lưu checkpoint cuối và chấm tập kiểm tra nội bộ của bộ phát triển. Bộ kiểm thử chính thức dành cho đánh giá end-to-end.

Có thể chạy ba fold bằng CLI từ thư mục dự án, sau khi cài PyTorch và các phụ thuộc PhoBERT:

```powershell
python -B -X utf8 -m training.gan_nhan.kfold --data data/du_lieu_khoi_phuc/kfold/phat_trien --out ket_qua_kfold --device cuda --fp16
```

Sinh lại dữ liệu 3-fold vào một thư mục mới bằng `python -B -X utf8 -m scripts.du_lieu.chia_tap_kfold --out data/du_lieu_khoi_phuc/kfold_rebuilt`. [Thống kê và SHA-256](../../data/du_lieu_khoi_phuc/kfold/THONG_KE.json)

## Huấn luyện năm bộ chấm hành chính

[Notebook bộ chấm hành chính](Train-3-fold-cham-hanh-chinh-Colab.ipynb) dùng cùng thư mục Drive với notebook gán nhãn. Đặt `nlp-cham-hanh-chinh-cv-v1.zip` trong `MyDrive/Colab Notebooks/NLP dia chi - 3-fold`. Notebook kiểm tra SHA-256 của gói trước khi đọc mã nguồn và dữ liệu.

Mặc định chạy 6 epoch cho mỗi lượt kiểm chứng chéo, batch 256, learning rate 0,003 và seed 42. Có 15 lượt huấn luyện gồm 3 fold cho mỗi bộ chấm. Chọn riêng `MODEL` hoặc `FOLD` trong notebook để chạy lại một phần.

Kết quả và checkpoint lưu trong `ket_qua_cham_hanh_chinh_cv_v1`. Checkpoint `last.pt` lưu sau mỗi epoch. Chạy lại cùng cấu hình và cùng dữ liệu để tiếp tục từ checkpoint. `best.pt` chọn theo top-1 validation, rồi theo loss validation khi top-1 bằng nhau. Báo cáo từng fold tách 21 ca, đoạn từng gặp và đoạn chưa gặp trong phần học. Tập test giữ riêng cho lượt chấm cuối.

Chạy từ thư mục dự án khi đã có PyTorch và GPU CUDA:

```powershell
python -B -X utf8 -m training.cham_hanh_chinh.train --device cuda --out .cache/admin-scoring-cv
```

## Tạo gói theo cấu trúc mã nguồn mới

Chạy tại gốc dự án, rồi đưa cặp tệp ZIP và SHA-256 tương ứng vào cùng thư mục trên Drive với notebook. Notebook ưu tiên gói mới khi có trong thư mục. Gói đã dùng trước đây vẫn chạy qua lệnh tương ứng của phiên bản đó.

```powershell
python -m scripts.dong_goi_huan_luyen colab-tagging --out .cache/bundles
python -m scripts.dong_goi_huan_luyen colab-admin-scoring --out .cache/bundles
```
