# Mô hình hồi quy trong dự báo y tế

Bài tập lớn học phần **Khai phá dữ liệu**, lớp Cao học Công nghệ thông tin 20.2, Trường Đại học Kinh doanh và Công nghệ Hà Nội.
Giảng viên hướng dẫn: TS. Bùi Ngọc Thăng.
Nhóm 3: Thạch Minh Quân, Nguyễn Thị Tình, Hà Đức Trung, Đỗ Thị Yên, Nguyễn Vạn Phúc.

Đề tài nghiên cứu Linear Regression và Random Forest Regression, áp dụng để dự báo chỉ số xét nghiệm
(Glucose, so sánh thêm Creatinine và ALT) trên dữ liệu 4.707 bệnh nhân tiểu đường, theo quy trình CRISP-DM.
Bộ `load_diabetes` của scikit-learn được dùng làm bộ đối chứng.

Báo cáo đầy đủ: [Báo cáo Khai phá dữ liệu - Hồi quy y tế - Nhóm 3.pdf](<Báo cáo Khai phá dữ liệu - Hồi quy y tế - Nhóm 3.pdf>)

## Cấu trúc

| Thư mục / tệp | Nội dung |
|---|---|
| `CSDL_TieuDuong.csv` | Dữ liệu gốc (UTF-8 có BOM, 4.707 dòng × 14 cột) |
| `src/` | Quy trình xử lý: kiểm tra dữ liệu, tiền xử lý, huấn luyện, đánh giá, sinh hình và bảng cho báo cáo |
| `outputs/` | Kết quả do code sinh: độ đo, dự đoán trên tập kiểm tra, mô hình đã huấn luyện (`models/*.joblib`) |
| `app/` | Ứng dụng web Flask dự báo chỉ số xét nghiệm từ mô hình đã huấn luyện |
| `report/` | Mã nguồn LaTeX của báo cáo; `figures/` và `tables/` do code sinh |

## Cài đặt

Cần Python 3.13.

```bash
pip install -r requirements.txt
```

Giữ đúng `scikit-learn==1.9.1` nếu muốn dùng ngay các mô hình có sẵn trong `outputs/models/`.
Dùng phiên bản khác thì chạy lại quy trình bên dưới để huấn luyện lại.

## Chạy ứng dụng web

```bash
python app/app.py
```

Mở http://127.0.0.1:5000 (trình duyệt tự mở; thêm `--no-browser` để tắt). Trên Windows có thể nhấp đúp `chay_ung_dung.bat`.

Ứng dụng có 4 trang: Dự báo, Dữ liệu, Mô hình, Đề tài.

## Chạy lại toàn bộ quy trình

Chạy từ thư mục gốc, mất khoảng 2 phút:

```bash
python -m src.data_audit     # thống kê mô tả, giá trị thiếu, giá trị điền sẵn, lỗi nhập liệu
python -m src.train          # chia 70/15/15, tinh chỉnh bằng 5-fold CV, lưu mô hình
python -m src.evaluate       # đánh giá trên tập kiểm tra, phần dư, độ quan trọng đặc trưng
python -m src.make_figures   # hình -> report/figures/
python -m src.make_tables    # bảng và số liệu -> report/tables/
```

Biên dịch báo cáo (cần XeLaTeX, font Times New Roman và Consolas):

```bash
cd report
latexmk -xelatex -interaction=nonstopmode main.tex
```

## Lưu ý

- Mọi bước tiền xử lý (điền thiếu, kẹp ngoại lai, chuẩn hóa) nằm trong `Pipeline` và chỉ học trên tập huấn luyện.
  Tập kiểm tra chỉ được dùng một lần, ở bước đánh giá cuối.
- Khi dự báo Glucose, không dùng cột `NguyCoTieuDuong` làm đầu vào vì nhãn này gần như được suy ra từ Glucose ≥ 7,0 mmol/L.
- Kết quả chỉ đúng trên bộ dữ liệu này. Đây là sản phẩm học tập, không dùng để chẩn đoán.
