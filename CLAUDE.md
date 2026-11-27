# CLAUDE.md — Báo cáo BTL Khai phá dữ liệu: Mô hình hồi quy trong dự báo y tế

Bài tập lớn học phần **Khai phá dữ liệu** (Cao học CNTT 20.2, Trường ĐH Kinh doanh và Công nghệ Hà Nội),
giảng viên **TS. Bùi Ngọc Thăng**.
Sản phẩm cuối: **báo cáo viết bằng LaTeX, biên dịch ra PDF**, giữ đúng khung báo cáo Mạng máy tính nâng cao
của nhóm (bìa, mục lục, danh sách hình/bảng, từ viết tắt, lời nói đầu, chương, tài liệu tham khảo), kèm **mã
Python chạy được** sinh toàn bộ số liệu, bảng và biểu đồ trong báo cáo.

Mọi trao đổi, nội dung báo cáo, chú thích, comment viết bằng **tiếng Việt có dấu**. Tên file, biến, hàm, nhãn
`\label`, macro viết tiếng Anh không dấu (snake_case).

---

## 1. Yêu cầu của nhóm trưởng (giữ nguyên tinh thần, không tự ý bớt)

1. **Đọc toàn bộ** báo cáo `Báo cáo Mạng máy tính nâng cao - IPsec VPN - Nhóm 3.pdf` để nắm cấu trúc (bìa, mục lục,
   danh sách hình/bảng, từ viết tắt, lời nói đầu, chương, bảng, đoạn mã, TLTK) → viết báo cáo mới bằng LaTeX,
   biên dịch ra PDF, **giữ đúng khung** đó.
2. **Thành viên nhóm giữ nguyên**; chỉ đổi học phần thành **KHAI PHÁ DỮ LIỆU**, giảng viên **TS. Bùi Ngọc Thăng**.
3. **Đề tài:** *Mô hình Hồi quy (Regression) trong Dự báo Y tế*
   - Nội dung: tìm hiểu các mô hình học máy (như **Linear Regression**, **Random Forest Regression**) để dự đoán
     các **giá trị định lượng liên tục**.
   - Tính ứng dụng (tùy chọn): thu thập dữ liệu y tế để dự đoán (ví dụ lịch sử bệnh án).
4. **Đọc lại thư mục `Slides/`** để nắm môn học dạy gì, rồi **áp dụng vào thư mục `Machine Learning/`** (sản phẩm
   chẩn đoán tiểu đường đã có, kèm dữ liệu mẫu `CSDL_TieuDuong.csv`): xử lý dữ liệu này **đúng yêu cầu của môn
   Khai phá dữ liệu** (quy trình CRISP-DM, hiểu dữ liệu, tiền xử lý có lý do, mô hình hóa, đánh giá).
5. Báo cáo viết **chi tiết từng chương**, có **biểu đồ, bảng biểu minh họa** cho quá trình xử lý dữ liệu và thuật toán.

## 2. Tài liệu đầu vào trong thư mục

| File / thư mục | Vai trò | Quyền |
|---|---|---|
| `Báo cáo Mạng máy tính nâng cao - IPsec VPN - Nhóm 3.pdf` | **Mẫu khung báo cáo** (52 trang, A4, XeLaTeX). | Chỉ đọc |
| `E:\Mang_May_Tinh_ThS\report\` | **Mã nguồn LaTeX của báo cáo mẫu** (`preamble.tex`, `cover.tex`, `figures/logo.png`…). Sao chép sang `report/` của dự án này rồi sửa — **không sửa bản gốc**. | Chỉ đọc |
| `Slides/` | Bài giảng môn (CRISP-DM, data understanding, preprocessing, distance & similarity, classification, clustering, association, recommender). | Chỉ đọc |
| `CSDL_TieuDuong.csv` (gốc thư mục dự án) | **Dữ liệu duy nhất** của dự án (`config.RAW_CSV`). Lấy từ sản phẩm cũ môn *Các hệ cơ sở tri thức*; thư mục sản phẩm cũ (trước là `Machine Learning/`) đã bỏ khỏi dự án ngày 27/11/2026. `Slides/` hiện cũng không còn trong thư mục. | **Chỉ đọc** — không sửa, không ghi đè dữ liệu |

### Nội dung slide cần bám (môn "Data analysis and mining")

| Bài giảng | Kiến thức dùng trong báo cáo |
|---|---|
| `course-introduction` | KDD, **CRISP-DM 6 pha**, các bài toán chính; slide *Regression* lấy đúng ví dụ y tế (dự đoán số ngày hồi phục sau mổ bằng Linear Regression / Random Forest Regression) → dẫn nhập đề tài |
| `data-understanding` | Kiểu thuộc tính (định danh, nhị phân, thứ tự, khoảng, tỉ lệ; rời rạc/liên tục); xu hướng trung tâm (mean, median, mode, midrange, dữ liệu lệch); độ phân tán (range, quantile, IQR, five-number summary, **boxplot**, phương sai); **tương quan Pearson, Spearman**, kiểm định **chi-square**; *tương quan ≠ nhân quả* |
| `data-preprocessing-and-preparation` | Làm sạch (giá trị thiếu: bỏ, hằng số, trung bình/trung vị, theo lớp, giá trị khả dĩ nhất; *giá trị thiếu chưa chắc là lỗi*; giá trị sai/không nhất quán; nhiễu: binning, **hồi quy**, phân tích ngoại lai); tích hợp (dư thừa, tương quan, bản ghi trùng); biến đổi (rời rạc hóa equi-width/equi-depth, mã hóa nhị phân, **min-max, z-score**, decimal scaling); rút gọn (**PCA**, chọn tập thuộc tính, histogram); **lấy mẫu** (ngẫu nhiên, bootstrap, **phân tầng**) |
| `distance-and-similarity` | Euclid, Manhattan, Minkowski → dùng nếu thêm KNN Regression làm mô hình đối chứng |
| `data-classification` | Cây quyết định (độ đo chia nút) → mở rộng sang **cây hồi quy CART** (giảm phương sai/MSE) và **Random Forest** (bagging); đánh giá, chia train/test, CV |
| `data-clustering`, `association-pattern-mining`, `recommender-systems` | Không bắt buộc; có thể dùng phân cụm (K-means) để phân nhóm bệnh nhân ở phần mở rộng |

## 3. Thông tin bìa báo cáo

Lấy **giống hệt** `cover.tex` của báo cáo Mạng (khung viền đôi, logo, khối thông tin căn trái), chỉ thay:

| Mục | Giá trị |
|---|---|
| Học phần | KHAI PHÁ DỮ LIỆU |
| Tiêu đề lớn | BÁO CÁO BÀI TẬP LỚN |
| Đề tài | "Nghiên cứu mô hình hồi quy (Linear Regression, Random Forest Regression) trong dự báo y tế và ứng dụng dự báo chỉ số xét nghiệm trên dữ liệu bệnh nhân tiểu đường" *(câu chữ có thể chỉnh, giữ ý)* |
| Nhóm thực hiện | **Nhóm 3** *(theo báo cáo mẫu; nếu học phần này dùng số nhóm khác thì sửa `report/cover.tex` và `preface.tex`)* |
| Học viên | Thạch Minh Quân · Nguyễn Thị Tình · Hà Đức Trung · Đỗ Thị Yên · Nguyễn Vạn Phúc (đúng thứ tự, đúng chính tả như bìa mẫu) |
| Lớp | Công nghệ thông tin 20.2 |
| Giảng viên hướng dẫn | TS. Bùi Ngọc Thăng |
| Thời gian | Hà Nội, tháng 11/2026 |

## 4. Định dạng (kế thừa nguyên `preamble.tex` của báo cáo Mạng)

- A4, lề trái 3 cm / phải 2 cm / trên-dưới 2,5 cm; **Times New Roman** (XeLaTeX + `fontspec`), mã **Consolas**;
  giãn dòng 1,3; thụt đầu dòng 1 cm; số trang giữa chân trang; bìa không đánh số, Mục lục bắt đầu trang 1.
- Thứ tự phần đầu: Bìa → Mục lục → Danh sách hình vẽ → Danh sách bảng → Danh mục từ viết tắt → Lời nói đầu.
- Chương: "Chương N" + tên **IN HOA đậm**; mục `N.M`, tiểu mục `N.M.K`.
- **Bảng và hình đánh số theo mục** (`Bảng 2.3.1`, `Hình 4.2.1`); chú thích bảng ở **trên**, hình ở **dưới**,
  căn giữa. **Đoạn mã đánh số theo chương** (`Đoạn mã 4.1`), khung viền, nền nhạt, số dòng bên trái.
- Bảng kẻ khung đầy đủ, hàng tiêu đề đậm, chữ trong ô nhỏ hơn thân bài (`tabularx`, `longtable`, cột `L{}`/`Y`).
- Trong văn bản luôn dẫn chiếu bằng `\ref` ("tại Bảng~\ref{tab:...}", "Hình~\ref{fig:...}").
- Công thức toán (OLS, MSE, RMSE, MAE, R², chuẩn hóa, Pearson…) viết bằng `amsmath`, đánh số `(N.k)`.
- Thêm định nghĩa `listings` cho **Python** (từ khóa `def, import, from, return, for, if, class, with`…).
- Kết luận và hướng phát triển, Tài liệu tham khảo là mục **không đánh số**, có trong mục lục (`\unnumchapter`).

## 5. Dữ liệu `CSDL_TieuDuong.csv` — sự thật đã kiểm tra (08/11/2026)

- **4.707 dòng × 14 cột**, mã hóa UTF-8 có BOM (`encoding="utf-8-sig"`), không có dòng trùng.
- Cột: `Tuoi`, `GioiTinh`, `Glucose` (mmol/L), `HbA1C` (%), `Cholesterol`, `HDL`, `LDL`, `Triglycerid` (mmol/L),
  `Creatinine` (µmol/L), `Ure` (mmol/L), `AcidUric` (µmol/L), `AST`, `ALT` (U/L), `NguyCoTieuDuong`.
- **Thiếu** rải rác, mỗi cột ≤ 5 ô (AcidUric 5, GioiTinh 4, Triglycerid 3…).
- **Không nhất quán:** `GioiTinh` có `Nam`, `Nữ`, `Male` (6), `Female` (5); nhãn có `TRUE`/`FALSE` lẫn
  `1`, `0`, `Có nguy cơ`, `Không có nguy cơ` (mỗi loại 1 dòng). Nhãn: 3.610 không / 1.097 có nguy cơ.
- **Lỗi nhập liệu rõ ràng:** HbA1C `8025` (thiếu dấu thập phân), Glucose `750`, Cholesterol `55`, Triglycerid max 59,4…
- **Giá trị điền sẵn (placeholder) — phát hiện quan trọng nhất:** một hằng số chiếm phần lớn cột, gần như chắc là
  giá trị điền thay cho "không xét nghiệm", **không phải** đo thật:

  | Cột | Giá trị lặp | Tỉ lệ dòng |
  |---|---|---|
  | LDL | 3,45 | 99,7% |
  | HbA1C | 8,025 | 96,3% |
  | AcidUric | 426,2 | 93,0% |
  | HDL | 1,6 | 90,7% |
  | Cholesterol | 5,5 | 77,0% |
  | Triglycerid | 2,1 | 76,9% |
  | Ure | 5,3 | 48,0% |
  | Glucose | 5,6 | 15,3% (718 dòng, **tất cả** nhãn "không nguy cơ") |
  | Creatinine | 85,2 | 12,2% (giá trị thứ hai chỉ 19 lần) |
  | AST | 25 | 6,5% |
  | ALT | 21,6 | 5,4% |

  → **Cả 11 cột xét nghiệm** đều có giá trị gai; chỉ `Tuoi` không. Quy tắc trong code: tần suất mode ≥ 2,5 × tần
  suất giá trị thứ hai (`config.PLACEHOLDER_RATIO`). Giá trị gai được coi là thiếu + cờ thiếu.
  **Đã kiểm chứng bằng thí nghiệm (V0–V5):** cờ thiếu giúp Linear Regression rõ nhất; loại cột thiếu > 90% làm mất
  HbA1C (thuộc tính liên quan mạnh nhất tới Glucose) và làm mô hình kém đi → chỉ loại cột thiếu > 99% (chỉ LDL,
  `config.DROP_MISSING_RATIO`).
- **Nhãn phân loại ≈ quy tắc Glucose ≥ 7,0 mmol/L** (khớp 99,2% trên 3.988 dòng Glucose đo thật: 0 + 31 dòng lệch) → khi hồi quy Glucose
  **tuyệt đối không** dùng `NguyCoTieuDuong` làm đầu vào (rò rỉ dữ liệu); nêu nhận xét này trong báo cáo.
- Ngoại lai có thể là bệnh lý thật (Creatinine 1.511,7; AST 534; ALT 580,9; Tuoi 1–105) → không xóa máy móc;
  phân biệt *lỗi nhập liệu* (sửa theo quy tắc) với *giá trị cực trị hợp lệ* (giữ, dùng log/winsorize trong Pipeline).
- Code cũ `Thach_Minh_Quan_KiemTra.py` điền trung vị và winsorize **trên toàn bộ dữ liệu trước khi chia** (rò rỉ),
  coi 8,025 là giá trị thật → báo cáo Khai phá dữ liệu nêu điểm này và làm lại đúng (mục 6).

## 6. Bài toán hồi quy và quy trình xử lý (theo CRISP-DM)

### Biến mục tiêu — đã chốt (08/11/2026, nhóm trưởng đồng ý phương án mặc định)

- **Chính: `Glucose`** (nối với sản phẩm chẩn đoán qua ngưỡng 7,0). **So sánh: `Creatinine`, `ALT`**
  (`config.TARGETS`). Chỉ dùng dòng có biến đích đo thật (không thiếu, không phải giá trị gai).
- Kết quả hiện tại (test): Glucose R² ≈ 0,12 (RF) — yếu, báo cáo nói thẳng; Creatinine ≈ 0,32 (RF), ALT ≈ 0,49
  (LR). Số chính xác luôn đọc từ `outputs/metrics.json` / `report/tables/numbers.tex`, không chép tay.

**Phần mở rộng (đã làm):** dùng thêm bộ dữ liệu công khai `sklearn.datasets.load_diabetes`
(442 bệnh nhân, 10 thuộc tính, mục tiêu = mức tiến triển bệnh sau 1 năm; Efron và cs., 2004) làm **bộ đối chứng**
cho bài toán dự báo y tế dạng hồi quy. Ghi rõ nguồn; không trộn với dữ liệu chính.

### Quy trình bắt buộc

1. **Business understanding:** người dùng (bác sĩ, sàng lọc), đầu ra là giá trị liên tục + khoảng sai số; công cụ
   hỗ trợ, không thay chẩn đoán; *tương quan ≠ nhân quả*.
2. **Data understanding:** bảng kiểu thuộc tính; thống kê mô tả (mean, median, mode, std, five-number summary);
   histogram, boxplot từng cột; heatmap Pearson & Spearman; chi-square giữa `GioiTinh` và nhãn; bảng giá trị thiếu
   và placeholder.
3. **Data preparation:**
   - Sửa lỗi nhập liệu bằng **quy tắc theo miền y khoa** (khoảng sinh lý hợp lý), đếm số ô đã sửa từng quy tắc;
     đồng bộ `GioiTinh`, nhãn. Các quy tắc theo từng dòng này được làm trước khi chia.
   - Chia **train/val/test = 70/15/15** (`random_state=42`; với hồi quy phân tầng theo nhóm phân vị của mục tiêu);
     test chỉ dùng **một lần** ở bước đánh giá cuối.
   - Điền thiếu (trung vị) + cờ thiếu, winsorize/log, `StandardScaler`, one-hot đặt **trong
     `sklearn.pipeline.Pipeline` / `ColumnTransformer`**, chỉ `fit` trên train (hoặc trong từng fold CV).
   - Minh họa trước/sau: boxplot trước–sau xử lý ngoại lai, histogram trước–sau log, so sánh min-max vs z-score;
     (tùy chọn) PCA 2D để trực quan hóa.
4. **Modeling:** mốc `DummyRegressor(mean)` → **`LinearRegression`** (cơ sở) → `Ridge`/`Lasso` (tùy chọn) →
   `DecisionTreeRegressor` (minh họa cây nông) → **`RandomForestRegressor`**; tinh chỉnh bằng `KFold(5)` /
   `GridSearchCV` trên train, chấm theo RMSE. Chọn mô hình theo CV, không theo test.
5. **Evaluation:** MAE, RMSE, R² (kèm MAPE nếu hợp lý) trên val và test; bảng so sánh mô hình; biểu đồ **dự đoán vs
   thực tế**, **phần dư** (residual vs fitted, histogram phần dư); hệ số LR (sau chuẩn hóa) và **feature importance**
   + **permutation importance** của RF; đường học / ảnh hưởng `n_estimators`, `max_depth`. Với mục tiêu Glucose: thêm
   bảng "dùng Glucose dự báo để sàng lọc ngưỡng 7,0" so với nhãn thật (Recall, Precision) — ghi rõ là minh họa.
6. **Deployment (tùy chọn):** mô tả cách tích hợp mô hình hồi quy vào web Flask hiện có. Nếu làm, viết thành bản
   mới trong `app/` của dự án này, **không sửa** `Machine Learning/`.

Chống rò rỉ & tái lập: `random_state=42` mọi nơi; không dùng `NguyCoTieuDuong` làm đặc trưng khi mục tiêu là
Glucose; không dùng tập test để chọn mô hình/siêu tham số/đặc trưng.

## 7. Khung nội dung báo cáo

- **Lời nói đầu** — bối cảnh dữ liệu y tế, đề tài, tóm lược các chương, câu chốt: số liệu Chương 4 sinh từ mã
  `src/` trên `CSDL_TieuDuong.csv`.
- **Danh mục từ viết tắt** — CRISP-DM, KDD, EDA, OLS, MSE, RMSE, MAE, MAPE, R², CART, RF, LR, CV, PCA, IQR, KNN,
  HbA1C, LDL, HDL, AST, ALT, ADA, WHO…
- **Chương 1. Tổng quan về khai phá dữ liệu và bài toán hồi quy trong y tế** — đặt vấn đề, tính cấp thiết; KDD &
  CRISP-DM; các bài toán chính (phân loại, hồi quy, phân cụm, luật kết hợp, ngoại lai); hồi quy khác phân loại thế
  nào; ứng dụng hồi quy trong y tế; mục tiêu, phạm vi, môi trường thực hiện (bảng phần cứng/phần mềm).
- **Chương 2. Hiểu dữ liệu và tiền xử lý dữ liệu** — cơ sở lý thuyết theo slide: kiểu thuộc tính, thống kê mô tả,
  boxplot, tương quan Pearson/Spearman, chi-square; làm sạch, tích hợp, biến đổi, chuẩn hóa, rút gọn, lấy mẫu;
  rò rỉ dữ liệu và Pipeline.
- **Chương 3. Các mô hình hồi quy** — Linear Regression (giả thiết, OLS, nghiệm chuẩn, ý nghĩa hệ số), Ridge/Lasso;
  cây hồi quy CART (tiêu chí chia giảm MSE, hình cây minh họa TikZ hoặc ảnh); Random Forest Regression (bagging,
  bootstrap, chọn ngẫu nhiên thuộc tính, OOB, độ quan trọng); độ đo MAE/RMSE/R²/MAPE; k-fold CV, overfitting,
  tinh chỉnh siêu tham số; bảng so sánh LR và RF.
- **Chương 4. Thực nghiệm: dự báo chỉ số xét nghiệm trên dữ liệu bệnh nhân tiểu đường** — mô tả bộ dữ liệu
  (từ điển dữ liệu); EDA (hình, bảng); tiền xử lý từng bước có số liệu trước/sau; đoạn mã Pipeline; huấn luyện,
  tinh chỉnh; kết quả, phân tích phần dư, độ quan trọng đặc trưng; so sánh các mục tiêu A/B/C; (tùy chọn) bộ
  `load_diabetes`; thảo luận hạn chế. Đối chiếu với sản phẩm phân loại cũ.
- **Kết luận và hướng phát triển** — kết quả đạt được, hạn chế (dữ liệu placeholder, mục tiêu khó dự báo, không có
  dữ liệu theo thời gian), hướng phát triển (Gradient Boosting/XGBoost, dữ liệu bệnh án theo thời gian, khoảng
  dự đoán, triển khai web).
- **Tài liệu tham khảo** — Han, Kamber & Pei, *Data Mining: Concepts and Techniques*; Aggarwal, *Data Mining: The
  Textbook* (2015); Leskovec, Rajaraman & Ullman, *Mining of Massive Datasets*; slide bài giảng của học phần;
  Breiman (2001), *Random Forests*, Machine Learning 45; Hastie, Tibshirani & Friedman, *The Elements of Statistical
  Learning* (2009); Pedregosa và cs. (2011), *Scikit-learn*, JMLR 12; Chapman và cs. (2000), *CRISP-DM 1.0*; Efron và
  cs. (2004), *Least Angle Regression* (nguồn `load_diabetes`); ADA *Standards of Care in Diabetes*; Bộ Y tế,
  *Hướng dẫn chẩn đoán và điều trị đái tháo đường típ 2*. Chỉ ghi tài liệu đã xác minh được; ghi chú nếu chưa.

**Hình/bảng tối thiểu nên có:** sơ đồ CRISP-DM (TikZ); sơ đồ quy trình xử lý dữ liệu của nhóm (TikZ); bảng từ điển
dữ liệu; bảng thống kê mô tả; bảng thiếu/placeholder; histogram/boxplot; heatmap tương quan; bảng quy tắc sửa lỗi
và số ô đã sửa; boxplot trước–sau; sơ đồ chia tập; minh họa cây hồi quy; sơ đồ Random Forest (TikZ); bảng siêu tham
số; bảng so sánh mô hình; dự đoán vs thực tế; phần dư; độ quan trọng đặc trưng.

**Không nhắc đường dẫn / tên tệp mã nguồn trong lời văn báo cáo** (`src/`, `*.py`, `outputs/`, `random_state`…)
— nhóm trưởng yêu cầu 08/11/2026 để báo cáo trực quan; mã chỉ xuất hiện trong khung Đoạn mã.

**Văn phong:** báo cáo bài tập lớn, không phải khóa luận. Không phóng đại ("tuyệt đối", "vượt trội", "triệt để").
Viết yếu tố "*liên quan / đóng góp vào dự đoán*", không viết "*gây ra*". Mọi kết quả ghi rõ chỉ trên bộ dữ liệu
này, không khẳng định giá trị lâm sàng.

## 8. Cấu trúc thư mục

```
E:\Data_MN\
├── CLAUDE.md
├── Báo cáo Mạng máy tính nâng cao - IPsec VPN - Nhóm 3.pdf   # mẫu khung — chỉ đọc
├── Slides/                    # bài giảng — chỉ đọc
├── CSDL_TieuDuong.csv         # dữ liệu gốc — chỉ đọc
├── src/
│   ├── config.py              # đường dẫn, RANDOM_STATE=42, tên cột, mục tiêu, nhóm cột — nguồn duy nhất
│   ├── data_audit.py          # thống kê mô tả, thiếu, placeholder, lỗi nhập liệu → outputs/
│   ├── preprocess.py          # quy tắc sửa lỗi, đồng bộ, chia tập, build_preprocessor() (Pipeline)
│   ├── train.py               # CV, tinh chỉnh, chọn mô hình → outputs/models/
│   ├── models.py  metrics.py  # 6 mô hình + lưới siêu tham số (kèm có/không log đích); MAE, RMSE, R², MAPE
│   ├── evaluate.py            # đánh giá val/test (chạm test duy nhất ở đây), phần dư, importance
│   ├── plot_style.py          # font Times New Roman, bảng màu (xanh #2a78d6, cam #eb6834, xanh lục #1baf7a)
│   ├── make_figures.py        # biểu đồ → report/figures/*.pdf (dpi=150, chữ tiếng Việt, dấu phẩy thập phân)
│   └── make_tables.py         # bảng LaTeX → report/tables/*.tex + numbers.tex (macro số liệu cho lời văn)
├── outputs/                   # metrics.json, *.csv, models/ (không gõ tay)
├── app/                       # ỨNG DỤNG WEB MỚI (thay sản phẩm cũ, xem mục 9b)
│   ├── app.py                 # Flask: trang + API; chỉ nạp mô hình, không huấn luyện lại
│   ├── model_service.py       # nạp outputs/models/*.joblib + kết quả; dự báo, mẫu từ tập test, số liệu trang
│   ├── validation.py          # kiểm tra đầu vào (số, dấu phẩy, miền hợp lệ) → HTTP 400 tiếng Việt theo trường
│   ├── reference.py           # trường nhập, ngưỡng tham chiếu, mẫu bệnh nhân, thông tin nhóm (TEAM)
│   ├── templates/             # base, predict, data, models, about, error, _icons (SVG kiểu Lucide)
│   └── static/                # css/app.css (token sáng/tối), js/ (common, charts SVG thuần, predict, data, models)
├── chay_ung_dung.bat          # nhấp đúp để chạy app
└── report/
    ├── main.tex  preamble.tex  cover.tex  abbreviations.tex  preface.tex  references.tex
    ├── chapters/ chap1.tex … chap4.tex  conclusion.tex
    ├── figures/               # logo.png (chép từ báo cáo Mạng), *.png/*.pdf do code sinh, TikZ
    ├── tables/                # *.tex do make_tables.py sinh, \input vào chương
    └── main.pdf               # sản phẩm → chép thành "Báo cáo Khai phá dữ liệu - Hồi quy y tế - Nhóm 3.pdf"
```

## 9. Lệnh thường dùng (Windows)

```powershell
# Python hệ thống 3.13 đã có pandas, numpy, scikit-learn 1.9, matplotlib, PyMuPDF (fitz)
cd E:\Data_MN
python -m src.data_audit
python -m src.train
python -m src.evaluate
python -m src.make_figures
python -m src.make_tables

# Biên dịch báo cáo (MiKTeX: xelatex, latexmk)
cd report; latexmk -xelatex -interaction=nonstopmode main.tex
```

## 9b. Ứng dụng web `app/` (viết lại toàn bộ từ sản phẩm cũ trong `Machine Learning/`)

- Chạy: `python app\app.py` (hoặc nhấp đúp `chay_ung_dung.bat`) → http://127.0.0.1:5000, tự mở trình duyệt
  (`--no-browser` để tắt). Cần chạy quy trình `src/` trước; thiếu kết quả thì app báo lỗi kèm lệnh cần chạy.
- 4 trang: **Dự báo** `/` (chọn Glucose/Creatinine/ALT, ô trống = chưa xét nghiệm, 3 mẫu kế thừa sản phẩm cũ +
  "Bệnh nhân thật (tập kiểm tra)" để so dự đoán với giá trị thật, thước đo vùng tham chiếu ± MAE, đối chiếu chỉ số,
  gợi ý thận trọng); **Dữ liệu** `/du-lieu`; **Mô hình** `/mo-hinh`; **Đề tài** `/de-tai` (nhóm, CRISP-DM, bảng
  so sánh với sản phẩm cũ, giới hạn). API: `POST /api/predict`, `GET /api/sample|data-summary|histogram|model-info`.
- Mọi chỉ số hiển thị đọc từ `outputs/` (không gõ cứng như sản phẩm cũ). Mức tin cậy theo R² test:
  < 0,2 thấp, < 0,4 trung bình, còn lại khá (`app.reliability`).
- Thiết kế theo skill UI/UX Pro Max: tông y tế cyan `#0E7490` + xanh lá, font Be Vietnam Pro (Figtree không có
  tiếng Việt), không dùng Neumorphism (rủi ro tương phản), icon SVG (không emoji), nút ≥ 44px, focus rõ, sáng/tối,
  `prefers-reduced-motion`, đáp ứng 390–1440px. Biểu đồ vẽ bằng SVG thuần → chạy được khi không có mạng
  (chỉ font Google cần mạng, có font dự phòng). Màu chuỗi LR `#2a78d6` / RF `#eb6834` khớp hình trong báo cáo.
- Flask không tự nạp lại template khi sửa (debug tắt) → khởi động lại app sau khi sửa `templates/`.

## 10. Lưu ý kỹ thuật

- Đường dẫn có dấu tiếng Việt làm hỏng `pdftotext`/`pdfinfo` → đọc PDF bằng Python (`fitz`) hoặc chép sang
  scratchpad với tên không dấu. Đọc `.pptx` bằng `zipfile` + XML (chưa cài `python-pptx`).
- `listings` trên XeLaTeX đảo thứ tự dấu tiếng Việt → giữ `texcl=true` (chú thích dàn như văn bản LaTeX; tránh
  ký tự `# % & _ $` trong comment của đoạn mã đưa vào báo cáo).
- Đoạn mã dạng float (`float=H`) xung đột với `texcl` khi có chú thích tiếng Việt → bọc mỗi `lstlisting` trong
  `\noindent\begin{minipage}{\linewidth} … \end{minipage}` để không bị ngắt trang.
- Số liệu trong lời văn dùng macro của `report/tables/numbers.tex` (ví dụ `\GluRfTestRtwo`, `\RuleAgree`); muốn thêm
  số mới thì thêm vào hàm `numbers()` của `make_tables.py`, không gõ tay.
- Heredoc của Git Bash làm hỏng `\` → tạo/sửa file `.tex` bằng công cụ Write/Edit.
- Biểu đồ matplotlib: font hỗ trợ tiếng Việt (Times New Roman hoặc DejaVu Sans), nhãn trục tiếng Việt, có đơn vị.
- Trước khi báo "xong": chạy lại toàn bộ `src/` từ đầu, biên dịch sạch (không `??`, không undefined reference,
  không overfull lớn); mở PDF so sánh trực quan bìa, mục lục, một trang bảng, một trang đoạn mã với báo cáo Mạng.

## 11. Những điều KHÔNG được làm

- Không sửa, xóa, ghi đè file trong `Machine Learning/`, `Slides/`, `E:\Mang_May_Tinh_ThS\`.
- Không gõ tay số liệu kết quả vào `.tex` — bảng/số đọc từ `outputs/` hoặc `report/tables/` do code sinh.
- Không fit bất kỳ bước tiền xử lý nào trên toàn bộ dữ liệu trước khi chia; không dùng test để chọn mô hình.
- Không dùng `NguyCoTieuDuong` làm đầu vào khi dự báo Glucose; không coi giá trị placeholder là số đo thật.
- Không chỉ báo một độ đo; không trình bày R² trên dữ liệu này như hiệu quả lâm sàng; không kết luận nhân quả.
- Không đổi đề tài, thứ tự chương, thông tin bìa khi chưa hỏi nhóm trưởng.

## 12. Tiến độ

- [x] Đọc báo cáo mẫu (có sẵn mã LaTeX gốc), slide môn học, sản phẩm cũ; kiểm tra sơ bộ dữ liệu (mục 5)
- [x] Chốt phương án mặc định (08/11/2026): mục tiêu Glucose + so sánh Creatinine, ALT; Nhóm 3; có `load_diabetes`
- [x] Dựng `report/` từ template báo cáo Mạng (bìa, preamble, listings Python)
- [x] `src/`: audit → tiền xử lý → huấn luyện → đánh giá → 17 hình, 21 bảng, 257 macro số liệu (chạy lại ~1,7 phút)
- [x] Viết Lời nói đầu, Từ viết tắt, Chương 1–4, Kết luận, TLTK (14 tài liệu)
- [x] Biên dịch `main.pdf` (68 trang, 0 lỗi, 0 overfull, 0 undefined) → `Báo cáo Khai phá dữ liệu - Hồi quy y tế - Nhóm 3.pdf`
- [ ] Nhóm rà soát nội dung; xác nhận số nhóm và câu chữ đề tài trên bìa
- [x] Ứng dụng web mới `app/` (4 trang, kiểm tra đầu vào, sáng/tối, đáp ứng mobile) — đã chụp kiểm tra giao diện
- [ ] (Tùy chọn) Bổ sung vào báo cáo Mục 4.8.3 ảnh chụp ứng dụng
