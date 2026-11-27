"""Cấu hình chung: đường dẫn, hằng số, nhóm cột — nguồn duy nhất cho toàn dự án."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_CSV = ROOT / "CSDL_TieuDuong.csv"
OUT_DIR = ROOT / "outputs"
MODEL_DIR = OUT_DIR / "models"
FIG_DIR = ROOT / "report" / "figures"
TAB_DIR = ROOT / "report" / "tables"

RANDOM_STATE = 42
CV_FOLDS = 5
TEST_SIZE = 0.15
VAL_SIZE = 0.15

LABEL_COL = "NguyCoTieuDuong"
GENDER_COL = "GioiTinh"
AGE_COL = "Tuoi"
LAB_COLS = ["Glucose", "HbA1C", "Cholesterol", "HDL", "LDL", "Triglycerid",
            "Creatinine", "Ure", "AcidUric", "AST", "ALT"]
NUMERIC_COLS = [AGE_COL] + LAB_COLS
FEATURE_COLS = [AGE_COL, GENDER_COL] + LAB_COLS

# Mục tiêu hồi quy: chính là Glucose; hai mục tiêu so sánh
MAIN_TARGET = "Glucose"
TARGETS = ["Glucose", "Creatinine", "ALT"]

# Giá trị "gai": tần suất mode >= PLACEHOLDER_RATIO lần tần suất giá trị đứng thứ hai
PLACEHOLDER_RATIO = 2.5
# Cột thiếu (sau khi coi giá trị gai là thiếu) vượt ngưỡng này trên tập train thì loại khỏi đầu vào
# (99%: chỉ loại cột gần như không có số đo thật; thí nghiệm V5 cho thấy ngưỡng 90% làm mất HbA1C)
DROP_MISSING_RATIO = 0.99
AGGRESSIVE_DROP_RATIO = 0.90
# Kẹp phân vị (winsorize) — học trên train
WINSOR_LOW, WINSOR_HIGH = 0.005, 0.995

# Ngưỡng sinh lý tối đa để phát hiện lỗi dịch dấu thập phân (giá trị > ngưỡng -> chia 10 đến khi hợp lệ)
PLAUSIBLE_MAX = {"Glucose": 50.0, "HbA1C": 20.0, "Cholesterol": 20.0}

# Ánh xạ đồng bộ giá trị phân loại
GENDER_MAP = {"nam": "Nam", "male": "Nam", "nữ": "Nữ", "nu": "Nữ", "female": "Nữ"}
LABEL_MAP = {"true": 1, "1": 1, "có nguy cơ": 1, "false": 0, "0": 0, "không có nguy cơ": 0}

# Mô tả cột (từ điển dữ liệu)
COLUMN_INFO = {
    "Tuoi": ("Tuổi", "năm", "Số, tỉ lệ"),
    "GioiTinh": ("Giới tính", "--", "Nhị phân"),
    "Glucose": ("Đường huyết lúc đói", "mmol/L", "Số, tỉ lệ"),
    "HbA1C": ("Hemoglobin gắn glucose", "%", "Số, tỉ lệ"),
    "Cholesterol": ("Cholesterol toàn phần", "mmol/L", "Số, tỉ lệ"),
    "HDL": ("HDL-Cholesterol", "mmol/L", "Số, tỉ lệ"),
    "LDL": ("LDL-Cholesterol", "mmol/L", "Số, tỉ lệ"),
    "Triglycerid": ("Triglycerid máu", "mmol/L", "Số, tỉ lệ"),
    "Creatinine": ("Creatinine máu (chức năng thận)", "µmol/L", "Số, tỉ lệ"),
    "Ure": ("Ure máu (chức năng thận)", "mmol/L", "Số, tỉ lệ"),
    "AcidUric": ("Acid uric máu", "µmol/L", "Số, tỉ lệ"),
    "AST": ("Men gan AST (GOT)", "U/L", "Số, tỉ lệ"),
    "ALT": ("Men gan ALT (GPT)", "U/L", "Số, tỉ lệ"),
    "NguyCoTieuDuong": ("Nhãn nguy cơ tiểu đường", "--", "Nhị phân"),
}
UNITS = {k: v[1] for k, v in COLUMN_INFO.items()}

MODEL_LABELS = {
    "dummy": "Dummy (trung bình)",
    "linear": "Linear Regression",
    "ridge": "Ridge Regression",
    "knn": "KNN Regression",
    "tree": "Decision Tree (CART)",
    "rf": "Random Forest Regression",
}
