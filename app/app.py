"""Ứng dụng web "Dự báo chỉ số xét nghiệm" — Nhóm 3, học phần Khai phá dữ liệu.

Chạy:  python app/app.py   (mở http://127.0.0.1:5000)
Server chỉ NẠP mô hình đã huấn luyện trong outputs/models/ — không huấn luyện lại.
"""
from __future__ import annotations

import sys
import threading
import webbrowser
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
ROOT = APP_DIR.parent
for p in (str(ROOT), str(APP_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from flask import Flask, jsonify, render_template, request  # noqa: E402

from src import config as C  # noqa: E402
from model_service import ModelService, ModelUnavailable  # noqa: E402
from reference import FIELD_GROUPS, FIELDS, PRESETS, TARGET_INFO, TEAM  # noqa: E402
from validation import InputError, validate_request  # noqa: E402

app = Flask(__name__, template_folder="templates", static_folder="static")
app.json.ensure_ascii = False

try:
    SERVICE: ModelService | None = ModelService()
    STARTUP_ERROR = None
except ModelUnavailable as exc:
    SERVICE, STARTUP_ERROR = None, str(exc)


@app.context_processor
def inject_common() -> dict:
    """Biến dùng chung cho mọi template."""
    return {"team": TEAM, "startup_error": STARTUP_ERROR, "active": request.endpoint}


def _service() -> ModelService:
    """Lấy dịch vụ mô hình hoặc báo lỗi 503 rõ ràng."""
    if SERVICE is None:
        raise ModelUnavailable(STARTUP_ERROR or "Mô hình chưa sẵn sàng.")
    return SERVICE


@app.errorhandler(ModelUnavailable)
def handle_unavailable(exc):
    """Thiếu mô hình: API trả 503, trang trả thông báo."""
    if request.path.startswith("/api/"):
        return jsonify({"error": str(exc)}), 503
    return render_template("error.html", message=str(exc)), 503


@app.errorhandler(InputError)
def handle_input_error(exc: InputError):
    """Lỗi dữ liệu nhập: HTTP 400, thông báo theo từng trường."""
    return jsonify({"error": exc.message, "fields": exc.errors}), 400


@app.errorhandler(404)
def handle_404(_):
    """Trang không tồn tại."""
    if request.path.startswith("/api/"):
        return jsonify({"error": "Không tìm thấy địa chỉ API."}), 404
    return render_template("error.html", message="Không tìm thấy trang bạn yêu cầu."), 404


@app.errorhandler(500)
def handle_500(_):
    """Lỗi máy chủ: không lộ traceback."""
    if request.path.startswith("/api/"):
        return jsonify({"error": "Có lỗi xảy ra phía máy chủ. Vui lòng thử lại."}), 500
    return render_template("error.html", message="Có lỗi xảy ra phía máy chủ."), 500


# ------------------------------------------------------------------ trang
def reliability(r2: float) -> tuple[str, str]:
    """Diễn giải R² trên tập test thành mức độ tin cậy bằng lời (kèm mức màu)."""
    if r2 < 0.2:
        return "Độ tin cậy thấp", "warn"
    if r2 < 0.4:
        return "Độ tin cậy trung bình", "info"
    return "Độ tin cậy khá", "ok"


def target_stats() -> dict:
    """Mô hình tốt nhất và độ đo test của từng biến đích (đọc từ outputs/, không gõ tay)."""
    if SERVICE is None:
        return {}
    out = {}
    for t in TARGET_INFO:
        best = SERVICE.summary[t]["best_model"]
        m = SERVICE.metrics[t]["test"][best]
        label, level = reliability(m["r2"])
        out[t] = {"best": best, "r2": m["r2"], "mae": m["mae"], "label": label, "level": level}
    return out


@app.route("/")
def predict_page():
    """Trang dự báo."""
    return render_template("predict.html", groups=FIELD_GROUPS, fields=FIELDS, presets=PRESETS,
                           targets=TARGET_INFO, default_target=C.MAIN_TARGET, stats=target_stats())


@app.route("/du-lieu")
def data_page():
    """Trang khám phá dữ liệu."""
    _service()
    return render_template("data.html")


@app.route("/mo-hinh")
def models_page():
    """Trang kết quả mô hình."""
    _service()
    return render_template("models.html", targets=TARGET_INFO, default_target=C.MAIN_TARGET)


@app.route("/de-tai")
def about_page():
    """Trang giới thiệu đề tài và nhóm."""
    return render_template("about.html")


# ------------------------------------------------------------------ API
@app.post("/api/predict")
def api_predict():
    """Dự báo một chỉ số từ các chỉ số còn lại."""
    target, values = validate_request(request.get_json(silent=True))
    return jsonify(_service().predict(target, values))


@app.get("/api/sample")
def api_sample():
    """Bệnh nhân ngẫu nhiên từ tập kiểm tra."""
    target = request.args.get("target", C.MAIN_TARGET)
    if target not in TARGET_INFO:
        raise InputError({"target": "Chỉ số không hợp lệ."})
    return jsonify(_service().sample(target))


@app.get("/api/data-summary")
def api_data_summary():
    """Tổng quan chất lượng dữ liệu."""
    return jsonify(_service().data_summary())


@app.get("/api/histogram")
def api_histogram():
    """Histogram một cột xét nghiệm."""
    col = request.args.get("col", "Glucose")
    if col not in C.LAB_COLS:
        raise InputError({"col": "Cột không hợp lệ."})
    return jsonify(_service().histogram(col))


@app.get("/api/model-info")
def api_model_info():
    """Kết quả mô hình cho một biến đích."""
    target = request.args.get("target", C.MAIN_TARGET)
    if target not in TARGET_INFO:
        raise InputError({"target": "Chỉ số không hợp lệ."})
    out = _service().model_info(target)
    out["benchmark"] = _service().benchmark()
    return jsonify(out)


if __name__ == "__main__":
    if STARTUP_ERROR:
        print("[CẢNH BÁO]", STARTUP_ERROR)
    url = "http://127.0.0.1:5000"
    if "--no-browser" not in sys.argv:
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    print(f"* Ứng dụng đang chạy tại {url}  (Ctrl + C để dừng)")
    app.run(host="127.0.0.1", port=5000, debug=False)
