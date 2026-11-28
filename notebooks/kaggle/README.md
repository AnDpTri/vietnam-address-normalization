# Huấn luyện gán nhãn địa chỉ trên Kaggle

Mã huấn luyện dùng 32 loại nhãn đoạn của bộ phát triển, tương ứng 65 nhãn BIO theo ký tự. Mỗi mô hình nhận câu gốc và dự đoán các đoạn `[start, end, label]`. Trường nhãn chuẩn, mã hành chính, đáp án sạch và vai trò của các địa danh trong câu dùng cho huấn luyện hoặc đánh giá theo mục đích tương ứng. Đầu vào mô hình chỉ sinh đặc trưng từ chuỗi nguyên văn.

| Notebook | Kiến trúc | Cấu hình ban đầu |
|---|---|---|
| `01-Char-CNN-CRF.ipynb` | Embedding ký tự, bốn lớp tích chập giãn và CRF giới hạn chuyển nhãn BIO | 6 epoch, batch 64, AdamW 0,001 |
| `02-PhoBERT.ipynb` | `vinai/phobert-base`, chiếu đặc trưng BPE về ký tự, thêm embedding ký tự và vị trí trong token, đầu phân loại BIO | 3 epoch, batch 16, tích lũy 2, AdamW 0,00002 cho encoder và 0,0002 cho đầu phân loại |

PhoBERT dùng RDRSegmenter trong VnCoreNLP theo hướng dẫn của tác giả. Bộ ánh xạ giữ vị trí ký tự trên câu gốc. Khi đầu ra tách từ biến đổi ký tự đến mức không thể ánh xạ một đối một, tokenizer BPE đọc chuỗi gốc và ghi số lượt dự phòng. Câu vượt 256 token báo rõ lỗi. [PhoBERT](https://github.com/VinAIResearch/PhoBERT#notes) · [VnCoreNLP](https://github.com/vncorenlp/VnCoreNLP) · [Tokenizer của VinAI](https://huggingface.co/vinai/phobert-base/tree/01daacda68afe13d83023d16ec647239e344a1e6)

Đã kiểm tra tiền xử lý PhoBERT trên đủ 280.476 câu của bộ phát triển. Tất cả ánh xạ về đúng số ký tự gốc, dài tối đa 52 token kể cả token đặc biệt. Số lượt dùng BPE dự phòng là 0. Cả hai mô hình đã chạy qua một lượt huấn luyện ngắn trên CPU, lưu checkpoint và nạp lại để tính điểm.

## Chạy trên Kaggle

1. Chạy `python -m scripts.dong_goi_huan_luyen kaggle-tagging --out .cache/bundles` từ gốc dự án và gắn `kaggle-gan-nhan-phat-trien.zip` vào một Dataset riêng tư. Notebook cũng nhận `kaggle-gan-nhan-A.zip` từ lượt trước. Gói có mã và các phân vùng train, validation, kiểm tra nội bộ của bộ phát triển. Bộ kiểm thử chính thức dành cho đánh giá end-to-end.
2. Nhập notebook tương ứng. Chọn **Add Input** để gắn Dataset, rồi chọn GPU trong **Settings**. Bật Internet ở notebook PhoBERT trong lượt đầu để tải thư viện, checkpoint và tệp tách từ. Notebook có thể tải JRE 17 vào thư mục làm việc khi phiên thiếu Java. [Kaggle Notebooks](https://www.kaggle.com/docs/notebooks) · [Kaggle Datasets](https://www.kaggle.com/docs/datasets) · [Eclipse Temurin](https://github.com/adoptium/temurin17-binaries/releases/tag/jdk-17.0.19%2B10)
3. Chạy với `CHAY_THU = True` để kiểm tra toàn luồng trên 64 câu mỗi phân vùng. Sau đó chuyển sang `CHAY_THU = False` để huấn luyện đầy đủ. Hai chế độ dùng thư mục kết quả riêng.
4. Trong `/kaggle/working/gan_nhan_dia_chi`, lấy `best.pt` và `ket_qua.json` của từng mô hình. `last.pt` chứa trạng thái optimizer, lịch học và lịch sử ở epoch đã lưu, dùng được với cấu hình cũ và `TIEP_TUC = True`.

## Cách so sánh

Hai mô hình dùng cùng 223.041 câu train, 30.198 câu dev và 27.237 câu test của bộ phát triển. Chọn checkpoint theo F1 trên dev, dùng tỷ lệ đúng toàn câu làm tiêu chí phụ. Chỉ chạy tập kiểm tra nội bộ của bộ phát triển sau khi đã chọn checkpoint. F1 tính trên **đoạn khớp cả ranh giới lẫn loại nhãn**. Tệp `ket_qua.json` có precision, recall, F1, tỷ lệ đúng toàn câu và thống kê theo nhóm lỗi, mã ca, loại nhãn. Loại `dac_khu` có mẫu trong train, còn dev và phần kiểm tra nội bộ có số đoạn tham chiếu bằng 0 cho loại này.

Kết quả so sánh ở bước này đo gán nhãn. Chọn tuyến hành chính, xử lý phủ định và chuyển đổi địa giới thuộc các bước sau.

## Chạy từ dòng lệnh

Dùng Python 3.11 trở lên và PyTorch 2.6 trở lên. Cài mã dự án bằng `python -m pip install -e .`. Trên Kaggle dùng bản PyTorch CUDA cài sẵn. Với PhoBERT, cài `requirements-phobert.txt` và kiểm tra `java -version`. Có thể cấp sẵn thư mục tài nguyên qua `--pretrained-model` và `--vncorenlp-dir`. Thư mục PhoBERT gồm `config.json`, `pytorch_model.bin`, `vocab.txt` và `bpe.codes` của phiên bản ghi trên.

```powershell
python -B -X utf8 -m training.gan_nhan.train --model char_cnn_crf --data data/phat_trien --out runs/char --device cuda --fp16
python -B -X utf8 -m training.gan_nhan.train --model phobert --data data/phat_trien --out runs/pho --device cuda --fp16
```

Nếu chạy từ dự án, dùng `--data data/du_lieu_khoi_phuc/bo_du_lieu/phat_trien` và cài phụ thuộc PhoBERT từ `notebooks/kaggle/requirements-phobert.txt`.
