"""Tạo tài liệu từ kết quả đã đo. Không tự tạo chỉ số/kết quả kiểm thử."""

import json
from pathlib import Path
import xml.etree.ElementTree as ET
from ml_pipeline.config import ROOT, REPORTS, MODELS, RAW


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, text):
    path = ROOT / path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.strip() + "\n", encoding="utf-8")


def test_counts(file):
    root = ET.parse(file).getroot()
    suites = list(root.iter("testsuite"))
    return {
        key: sum(int(s.get(key, "0")) for s in suites)
        for key in ["tests", "failures", "errors", "skipped"]
    }


def write_docs():
    final = read(REPORTS / "final_evaluation.json")
    training = read(REPORTS / "training_summary.json")
    benchmark = read(REPORTS / "benchmark.json")
    smoke = read(REPORTS / "http_smoke.json")
    thresholds = read(MODELS / "risk_thresholds.json")
    metadata = read(RAW / "metadata.json")
    pytests = test_counts(REPORTS / "pytest.xml")
    frontend = test_counts(REPORTS / "frontend-tests.xml")
    environment = (
        read(REPORTS / "environment_check.json")
        if (REPORTS / "environment_check.json").exists()
        else {}
    )
    total = int(sum(v["rows"] for v in final["split_manifest"]["splits"].values()))
    model_rows = "\n".join(
        f"| {name} | {m['precision']:.4f} | {m['recall']:.4f} | {m['f1']:.4f} | {m['pr_auc']:.4f} | {m['roc_auc']:.4f} | {m['fp']:,} | {m['fn']:,} |"
        for name, m in final["test"].items()
    )
    split_rows = "\n".join(
        f"| {name} | {m['min_step']}–{m['max_step']} | {m['rows']:,} | {m['fraud']:,} |"
        for name, m in final["split_manifest"]["splits"].items()
    )
    write(
        Path("README.md"),
        f"""
# VaultGuard · Nền tảng giám sát rủi ro giao dịch

**Xây dựng nền tảng giám sát và cảnh báo gian lận giao dịch tài chính số dựa trên mô hình học máy kết hợp luật nghiệp vụ.**

FastAPI + React/TypeScript + PaySim + Logistic Regression/XGBoost/LightGBM. Giao diện tiếng Việt, bảng màu sáng theo ảnh tham chiếu: nền `#F8FAFC`, card trắng, xanh `#2563EB`, sidebar navy; hỗ trợ giao diện tối. Font Be Vietnam Pro được lưu cục bộ cùng giấy phép.

## Chạy trên máy hiện tại

Dự án đã cài dependency, tải PaySim, chạy notebook, đóng gói HDF5, migration và seed SQLite theo lựa chọn của người dùng. **SQLite là cấu hình kiểm thử hiện tại; kết nối MySQL chưa được kiểm thử.**

1. Chạy `run_all.bat` trong thư mục dự án. Hai tiến trình chạy nền, không mở cửa sổ terminal mới.
2. Mở **http://127.0.0.1:5173/**. API và Swagger: **http://127.0.0.1:8000/docs**.
3. Xem tài khoản và mật khẩu tạo ngẫu nhiên tại [.runtime/local-account.txt](.runtime/local-account.txt). Mật khẩu không được ghi trong source/log; không commit tệp này.
4. Dùng `stop_all.bat` để dừng đúng hai tiến trình được script ghi nhận.

Có thể chạy riêng `run_backend.bat` và `run_frontend.bat`, dừng bằng Ctrl+C ở từng terminal. `run_all.bat` từ chối nếu cổng 8000/5173 đang được chương trình khác sử dụng, không tự tắt chương trình đó.

## Thiết lập trên máy khác

Yêu cầu Windows 10/11, Python **3.12**, Node.js LTS (khuyến nghị 22 hoặc 24), npm, khoảng 3 GB đĩa trống, CPU; không cần GPU, Docker hoặc cloud. Chế độ FAST phù hợp máy 8 GB RAM; FULL cần đo lại tài nguyên trước khi chạy.

```powershell
py -3.12 -m venv .venv
.\\.venv\\Scripts\\python.exe -X utf8 -m pip install -r requirements-lock.txt
npm.cmd --prefix frontend ci
.\\.venv\\Scripts\\python.exe -X utf8 -m scripts.init_local
.\\.venv\\Scripts\\python.exe -X utf8 -m scripts.download_dataset
.\\.venv\\Scripts\\python.exe -X utf8 -m nbconvert --to notebook --execute main.ipynb --inplace --ExecutePreprocessor.timeout=3600
.\\.venv\\Scripts\\python.exe -X utf8 -m alembic upgrade head
.\\.venv\\Scripts\\python.exe -X utf8 -m scripts.seed_demo
```

Hoặc chạy `setup.bat`, script kiểm tra công cụ, cài thư viện, tải dữ liệu, chạy notebook và seed. `requirements-lock.txt` khóa môi trường đã chạy; hai tệp requirements gốc mô tả nhóm thư viện. Không dùng Python 3.14 cho môi trường này. Các lệnh dùng `-X utf8` để tránh lỗi bảng mã Windows; dùng `npm.cmd` khi PowerShell chặn `npm.ps1`.

## Dữ liệu và nghiên cứu đã thực hiện

- Nguồn chính thức: [Kaggle · ealaxi/paysim1](https://www.kaggle.com/datasets/ealaxi/paysim1).
- CSV gốc: **{total:,} giao dịch, 11 cột**, {metadata["bytes"]:,} bytes. Giữ nguyên trong `data/raw/`.
- SHA-256: `{metadata["sha256"]}`. `data/raw/metadata.json` lưu nguồn, ngày xác minh và nội dung chính xác theo hash.
- [main.ipynb](main.ipynb) đã chạy đầy đủ, có đầu ra, nhận xét tiếng Việt và 15 biểu đồ EDA >=170 DPI. Biểu đồ mẫu và thống kê toàn bộ được ghi rõ phạm vi.
- Lần chạy thực tế: **{final["mode"]}**, train lấy Bernoulli 8% với seed 42; validation/test nguyên vẹn. Không có kết quả FULL_MODE được công bố.
- Train/validation/test không trùng step. Validation tách ba phần: early stopping, calibration, chọn ngưỡng. Chọn mô hình cây bằng PR-AUC validation.
- Mô hình được chọn: **{final["chosen_model"]}**, hybrid alpha **{final["alpha"]}**, ngưỡng cảnh báo **{thresholds["hybrid"] * 100:.4f}/100**.
- Web đã nhập **{smoke["transactions"]:,}** mẫu PaySim ngẫu nhiên từ test sau khóa mô hình và sinh **{smoke["alerts"]:,}** cảnh báo lúc kiểm tra. Đây là phạm vi demo, không phải toàn bộ dữ liệu nghiên cứu. Giao dịch nhập tay không được nhận là PaySim gốc.

| Tập | Step | Số giao dịch | Ca gian lận |
|---|---:|---:|---:|
{split_rows}

Xem [báo cáo mô hình](docs/model_evaluation.md) để đọc precision/recall và sự đánh đổi; không gọi điểm hybrid là xác suất. PaySim là mô phỏng, tiền theo đơn vị PaySim; không quy đổi thành VND/USD. Không chặn/chuyển tiền thật.

## MySQL 8

Giữ SQLite để dùng ngay hoặc tạo MySQL database theo [database/schema.sql](database/schema.sql). Khi dùng Alembic, **chỉ tạo database rỗng**, không chạy thêm toàn bộ DDL thủ công rồi migration lại. Tạo tài khoản DB riêng với quyền cần thiết trên `fraud_monitoring_db`; điền `.env` cục bộ:

```dotenv
DATABASE_URL=mysql+pymysql://fraud_app:URL_ENCODED_PASSWORD@127.0.0.1:3306/fraud_monitoring_db?charset=utf8mb4
```

Sau đó chạy `python -m alembic upgrade head` và `python -m scripts.seed_demo` từ virtual environment. Không gửi mật khẩu qua chat, không commit `.env`. Khi chuyển DB, dữ liệu SQLite không tự sao chép; seed nhập lại đúng CSV demo. [Schema và ERD](docs/database_design.md) có 15 bảng; DDL MySQL đã biên dịch, chưa chạy trên MySQL trong phiên này.

## Kiểm thử

`verify_project.bat` chạy kiểm tra artifact, pytest, production build và React DOM tests. Kiểm thử React riêng:

```powershell
npm.cmd --prefix frontend test
```

Fixture DOM đọc `outputs/reports/ui_fixture.json`, được trích xuất từ API local thật; fixture này chỉ dùng cho test, không nhập vào sản phẩm. Khi cần tạo lại fixture/HTTP smoke: chạy `run_all.bat`, rồi `python -m scripts.smoke_http`. Benchmark đọc dữ liệu, không sửa cảnh báo: `python -m scripts.benchmark`.

Kết quả xác minh: **{pytests["tests"] - pytests["failures"] - pytests["errors"]}/{pytests["tests"]} ca Python**, **{frontend["tests"] - frontend["failures"] - frontend["errors"]}/{frontend["tests"]} ca React DOM**, **{len(smoke["checks"])} kiểm tra HTTP/static route**. Báo cáo chi tiết và giới hạn ở [docs/testing_report.md](docs/testing_report.md). Chưa xác minh trực quan responsive trong trình duyệt vì kết nối Browser của phiên không khả dụng.

## Cấu trúc

```text
main.ipynb                 Notebook đã thực thi
ml_pipeline/               Data, features, rules, EDA, train, evaluate, artifacts
backend/app/               FastAPI, auth, schemas, database, services, model loader
frontend/src/              React pages, component dùng chung, API, types, tests
data/raw/                  PaySim gốc và metadata (không ghi đè)
data/processed/            Ma trận, mẫu EDA, split manifest
data/demo/                 CSV mẫu và metadata, seed 42
models/                    HDF5, feature schema, ngưỡng, registry
models/native/             UBJ XGBoost, TXT LightGBM, JSON hệ số LR
outputs/figures/           EDA, confusion matrices, PR/ROC, SHAP, threshold curve
outputs/reports/           CSV/JSON nghiên cứu, JUnit, HTTP smoke, benchmark
database/                  Alembic, schema MySQL, ERD
docs/                      Hướng dẫn, thiết kế, kiểm thử, sơ đồ Mermaid
scripts/                   Download, packaging, seed, benchmark, start/stop
```

## Huấn luyện lại và giới hạn phiên bản

Notebook mặc định dùng kết quả đã khóa khi chúng đầy đủ. Muốn thực nghiệm mới, sao lưu riêng `models/`, `outputs/` và `data/processed/split_manifest.json`, dừng backend và dùng `python -m ml_pipeline.train --full --force` (hoặc bỏ `--full` để chạy FAST). `--force` ghi đè kết quả nghiên cứu hiện tại; không chọn tham số từ test cũ. Tạo CSDL mới hoặc quy trình migration phiên bản trước khi seed một phiên bản nghiên cứu khác: registry hiện tại quản lý ba artifact thuộc một lần huấn luyện. Không hot-retrain trong API.

Không đổi nhãn/feature/schema để làm đẹp kết quả. Notebook từng được chạy lại sau lỗi serialize tham số NaN; không thay đổi thiết kế hay chọn tham số từ test. Các chỉ số hiện tại là lần chạy thành công đã lưu. LR lưu hệ số/scaler, không pickle. HDF5 chứa payload native, calibration, schema, threshold và hash. Loader kiểm tra phiên bản thư viện chính xác; thiếu artifact trả 503.

## Xử lý lỗi thường gặp

| Lỗi | Cách xử lý |
|---|---|
| `python` không có trong PATH | Dùng `.venv\\Scripts\\python.exe`; tạo venv bằng `py -3.12`. |
| PowerShell chặn npm | Dùng `npm.cmd`, không cần đổi policy hệ thống. |
| Lỗi ký tự tiếng Việt | Thêm `-X utf8` vào lệnh Python; script đã cấu hình. |
| Kaggle yêu cầu xác thực | Lấy token trong Kaggle Settings > API. Lưu `%USERPROFILE%/.kaggle/kaggle.json` có quyền đọc riêng, hoặc biến môi trường được CLI hỗ trợ. Không lưu token trong repo. Chạy lại download. |
| MySQL access denied | Kiểm tra user, password đã URL-encode, port 3306 và quyền DB; giữ SQLite trong lúc xử lý. |
| Model 503 / lệch version | Chạy notebook, `scripts.verify_models`; dùng `requirements-lock.txt`, không đổi tên pkl thành h5. |
| Cổng đang bận | Dừng đúng tiến trình của dự án qua `stop_all.bat`; không tắt chương trình khác. |
| Không đăng nhập được | Đọc tài khoản `.runtime/local-account.txt`; phiên 30 phút, token giữ trong bộ nhớ nên tải lại trang cần đăng nhập lại. |
| Backend không lên | Xem `.runtime/backend-error.log`, chạy migration và kiểm tra `.env`. |
| Dashboard trống | Kiểm tra bộ lọc và `scripts.seed_demo`; không nhập toàn bộ 6 triệu dòng chỉ để demo. |

Các tài liệu: [Kiến trúc](docs/system_architecture.md) · [ML pipeline](docs/ml_pipeline.md) · [API](docs/api_documentation.md) · [Hướng dẫn người dùng](docs/user_manual.md) · [Nghiệm thu](docs/acceptance_checklist.md).
""",
    )
    write(
        Path("docs/model_evaluation.md"),
        f"""
# Kết quả đánh giá mô hình

Phiên bản `{final["version"]}` · `{final["mode"]}` · kết quả đọc trực tiếp từ `outputs/reports/final_evaluation.json`. Tập test {final["test"]["hybrid"]["rows"]:,} giao dịch. Mô hình **{final["chosen_model"]}** được chọn từ validation, không được đổi sang mô hình có test đẹp hơn.

| Phương pháp | Precision | Recall | F1 | PR-AUC | ROC-AUC | FP | FN |
|---|---:|---:|---:|---:|---:|---:|---:|
{model_rows}

Hybrid alpha={final["alpha"]}, ngưỡng {thresholds["hybrid"] * 100:.6f}/100. Phân biệt xác suất ML đã hiệu chỉnh Platt với điểm ưu tiên kết hợp luật. Precision thấp cho thấy nhiều cảnh báo nhầm; không thể dùng điểm để kết luận gian lận. XGBoost có kết quả test khác mô hình được chọn; quy trình không đổi lựa chọn sau khi xem test. Hybrid đánh đổi precision/recall với mô hình riêng; cần đọc đồng thời FP, FN và ngân sách cảnh báo.

Tỷ lệ lớp thay đổi mạnh theo thời gian: train {final["split_manifest"]["splits"]["train"]["fraud"] / final["split_manifest"]["splits"]["train"]["rows"]:.4%}, test {final["split_manifest"]["splits"]["test"]["fraud"] / final["split_manifest"]["splits"]["test"]["rows"]:.4%}. Đây là giới hạn thực tế của thí nghiệm này; calibration và ngân sách validation không bảo đảm hiệu quả trên phân bố mới. Không đánh giá bằng accuracy đơn lẻ.

15 biểu đồ EDA trong `outputs/figures`; PR/ROC, sáu ma trận nhầm lẫn, feature importance, SHAP 128 mẫu và phân tích ngưỡng validation đã xuất. `false_positive_analysis.csv`, `false_negative_analysis.csv` và `errors_by_type.csv` hỗ trợ xem loại giao dịch khó phân biệt. Không dùng các lỗi test để chỉnh mô hình.

Thời gian suy luận toàn tập test nằm ở `model_comparison.csv`. Số 0 cho baseline/hybrid trong tệp thô nghĩa là **chưa đo riêng**, giao diện hiển thị “—”. Benchmark riêng đã đo 1/100/1.000/12.000 giao dịch, đọc `benchmark.json` để phân biệt inference thuần và HTTP.

`training_summary.json` ghi lại hai ứng viên độ sâu, tham số được chọn, class weights, số mẫu, phiên bản thư viện, thời gian fit và sai số save/load. Giá trị null trong tham số thư viện thể hiện mặc định hoặc missing=NaN đã chuẩn hóa JSON, không phải kết quả ML giả.

Mô hình chính loại toàn bộ số dư, isFraud/isFlaggedFraud và ID trực tiếp. Luật lịch sử chỉ có hiệu lực online khi có đủ dữ liệu quá khứ; chưa có đánh giá offline đầy đủ cho các luật này. Không triển khai thực nghiệm số dư gây leakage vì đây là thí nghiệm phụ tùy chọn. FULL_MODE chưa chạy. Không có khẳng định hiệu quả trên giao dịch ngân hàng thực tế.
""",
    )
    write(
        Path("docs/ml_pipeline.md"),
        """
# Quy trình dữ liệu và Machine Learning

`download_dataset` tải PaySim công khai từ Kaggle; khi cần xác thực, hướng dẫn token an toàn và không sinh dữ liệu thay thế. CSV gốc không ghi đè. Checksum xác định nội dung nguồn. `prepare` đọc chunk 200.000, thống kê toàn bộ 11 cột, missing, giá trị bất hợp lệ và phân bố step/type/label; lỗi thì dừng để xử lý theo chính sách rõ ràng.

Ranh giới 70/15/15 được xác định từ tích lũy số dòng theo step và lưu trước fit. Cả FAST/FULL dùng cùng toàn bộ validation/test. FAST chỉ Bernoulli-sample 8% train, seed 42; không tăng mẫu gian lận để trình bày như tỷ lệ tự nhiên. Validation chia theo step: tuning 50%, calibration 25%, threshold selection 25%. Không có step giao nhau. Ma trận float32, LR scaler fit train; one-hot cố định, loại lạ bị từ chối.

Đặc trưng chung ở `ml_pipeline/features.py`: amount/log_amount, hour sin/cos, day_index, merchant flag và năm biến type. Bốn số dư có thể bị ảnh hưởng khi gian lận bị hủy trong mô phỏng; loại khỏi mô hình chính. ID gửi/nhận không được học thuộc. Lịch sử không nằm trong mô hình chính nên không có quy ước missing lịch sử ML không nhất quán.

LR balanced; XGBoost/LightGBM dùng sqrt(negative/positive) và hai ứng viên max_depth 4/6. Early stopping trên tuning. Platt fit logit trên calibration; không fit calibration/test lẫn nhau. Chọn cây bằng PR-AUC phần validation selection. Chọn ngưỡng tối đa recall trong ngân sách 3%, hòa chọn precision. Alpha từ .5/.65/.8/.9/1, chọn theo validation. Test sau đóng băng, không chọn lại sau test.

Rule Engine: R001 quantile .99 số tiền mẫu train; R006 quantile .9 nhóm TRANSFER/CASH_OUT mẫu train. R002–R005/R007 dùng lịch sử cùng sender trong [step-24, step), cần >=3 dòng. Các giao dịch cùng step không được coi là quá khứ. Không có lịch sử không phát sinh điểm. R002 xét các step thuộc giờ trước, R003 tổng 24 step, R004 lệch trung bình, R005 số đích, R007 khoảng cách giờ tròn. Trọng số là cấu hình nghiệp vụ; alpha/ngưỡng được kiểm định, không giả định trọng số luật đã tối ưu. Luật mới chỉ từ hai điều kiện số tiền có sẵn, không eval.

Artifact HDF5 thật chứa payload UBJ/TXT/JSON hệ số LR, metadata JSON, schema, calibration, threshold, phiên bản thư viện và checksum payload. Registry ghi checksum cả tệp. Loader từ chối file ngoài models, sai schema, kiểu hoặc version. Round-trip atol=1e-6, rtol=1e-5. Không unpickle. `scripts.package_models` hoàn thiện metadata triển khai, cập nhật registry và kiểm tra; việc lưu native/HDF5 ban đầu diễn ra cùng fit để đối chiếu đối tượng gốc.

Backend load artifact một lần ở lifespan, giữ tham chiếu mô hình/ngưỡng nhất quán trong mỗi batch khi admin đổi mô hình. Không fit trong API. Mô hình phụ dùng alpha=1 và ngưỡng ML riêng đã chọn trên validation. Kết quả cũ không bị chấm lại ngầm; API phân tích batch idempotent cho giao dịch đã có prediction. Phiên bản luật và toàn bộ cấu hình lúc quyết định nằm trong prediction.details để truy vết.

Mẫu demo chọn 12.000 dòng bằng random-key reservoir seed 42 trên test sau khóa. CSV ghi source_row gốc, metadata và nhãn đối chiếu. Dashboard chỉ thống kê những giao dịch thực sự đã nhập. ML/decision APIs không trả isFraud và cấm thêm nhãn trong input. Giao dịch nhập tay tách nguồn qua import_id=null. Test unit dùng dữ liệu điều kiện nhỏ hoặc mẫu PaySim, không được nhập vào demo.
""",
    )
    write(
        Path("docs/database_design.md"),
        """
# Thiết kế cơ sở dữ liệu

Đích triển khai: MySQL 8, `fraud_monitoring_db`, utf8mb4. Phiên chạy đã kiểm thử: SQLite theo lựa chọn của người dùng. `database/schema.sql` biên dịch từ SQLAlchemy bằng MySQL dialect; chưa xác minh kết nối thực MySQL. Alembic quản lý revisions 001_initial và 002_rule_templates. Không chạy schema SQL đầy đủ và migration vào cùng một DB đã tồn tại bảng.

15 bảng: users, roles, transactions, transaction_imports, risk_predictions, business_rules, rule_versions, rule_triggers, fraud_alerts, alert_histories, alert_notes, model_versions, audit_logs, system_settings, dashboard_aggregates. Bảng aggregates dự phòng chưa được dùng để cache; dashboard tổng hợp SQL tại request.

PK/FK được khai báo trong models; index cho email, sender, step/type, amount/status, risk level/score, alert status và action. Một prediction/transaction trong phiên vận hành hiện tại; một alert/prediction. Cặp import_id+source_row là duy nhất, không gộp các dòng có cùng nội dung. SHA-256 file import duy nhất để retry cùng tệp không nhân đôi. Tránh tự xóa các giao dịch có thuộc tính trùng.

Nhập CSV tối đa 20 MB/100.000 dòng. Kiểm tra toàn bộ trước, ghi theo chunk 5.000 trong transaction; lỗi DB rollback toàn bộ. Nhãn thật chỉ lưu đối chiếu, không xuất ra luồng quyết định. amount dùng Float cho PaySim nghiên cứu, không phải sổ cái kế toán tiền thật. Model/rule metadata được lưu bằng JSON. Các timestamp là UTC; giao diện chuyển giờ Việt Nam, step vẫn là giờ mô phỏng.

Role admin/analyst tham chiếu qua roles. Mật khẩu Argon2, không plain text. token_version tăng khi logout, khóa, đổi quyền hoặc reset để thu hồi phiên. Cảnh báo tách status xử lý và conclusion điều tra. Notes/history ghi user/time; audit ghi hành động backend. Không lưu token/password trong audit.

ERD đầy đủ: [database/erd.mmd](../database/erd.mmd). Sơ đồ tóm tắt:

```mermaid
erDiagram
  roles ||--o{ users : role_id
  users ||--o{ transaction_imports : user_id
  transaction_imports ||--o{ transactions : import_id
  transactions ||--o| risk_predictions : transaction_id
  model_versions ||--o{ risk_predictions : model_id
  risk_predictions ||--o{ rule_triggers : prediction_id
  business_rules ||--o{ rule_triggers : rule_id
  business_rules ||--o{ rule_versions : rule_id
  risk_predictions ||--o| fraud_alerts : prediction_id
  fraud_alerts ||--o{ alert_notes : alert_id
  fraud_alerts ||--o{ alert_histories : alert_id
  users ||--o{ audit_logs : user_id
```
""",
    )
    write(
        Path("docs/user_manual.md"),
        """
# Hướng dẫn sử dụng

1. Chạy `run_all.bat`, mở localhost:5173, đọc tài khoản local trong `.runtime/local-account.txt`. Đăng nhập bằng email/mật khẩu. Phiên tối đa 30 phút; token chỉ ở bộ nhớ, refresh trang cần đăng nhập lại.
2. **Tổng quan:** xem giao dịch đã nhập, đã phân tích, nghi vấn và cảnh báo mở. Lọc loại/rủi ro/step; 24 step gần nhất dựa trên step lớn nhất dữ liệu, không dùng đồng hồ thực. Làm mới truy vấn backend. Tải báo cáo xuất giao dịch theo bộ lọc.
3. **Quản lý giao dịch:** tìm ID hoặc tài khoản, chọn loại/trạng thái/rủi ro/số tiền, sắp theo mới nhập/giá trị/điểm. Phân trang server. Chọn các dòng và phân tích batch; dòng đã phân tích giữ kết quả cũ. Mở drawer xem ML, luật, điểm và giải thích.
4. **Nhập CSV:** chọn hoặc kéo thả CSV có step,type,amount,nameOrig,nameDest. Giới hạn 20 MB/100.000 dòng. Định dạng PaySim 11 cột được chấp nhận. Các dòng không hợp lệ làm lần nhập thất bại nguyên tử. Sau nhập, chọn các dòng chưa phân tích để chạy mô hình. Không upload dữ liệu tiền thật vào môi trường nghiên cứu này.
5. **Phát hiện gian lận:** nhập loại, giá trị, sender, destination, step; xem xác suất ML, điểm luật, hybrid, model version và đóng góp đặc trưng. Nhập tay tạo giao dịch mới riêng, không giả là bản ghi PaySim chính thức. Điểm là hỗ trợ ưu tiên, không kết luận gian lận.
6. **Trung tâm cảnh báo:** lọc, mở hồ sơ, phân công người phụ trách, chuyển trạng thái, ghi kết luận riêng, thêm ghi chú và xem lịch sử. Trạng thái Mới/Đang xem xét/Cần xác minh/Đã xử lý/Đã đóng. Kết luận Chưa xác định/Gian lận xác nhận/Báo động nhầm.
7. **Phân tích thống kê:** biểu đồ lấy số lượng/giá trị thực trong DB. Đơn vị PaySim. Không coi số demo là số lượng toàn bộ dataset.
8. **Đánh giá mô hình:** chọn từng hàng để xem confusion matrix, PR/ROC, bảng FP/FN và thời gian đo. Importance/SHAP thuộc mô hình đã chọn trong nghiên cứu; không phải mô hình được lựa chọn sau khi nhìn test. Các tỷ lệ thấp vẫn giữ nguyên kết quả thực đo.
9. **Luật nghiệp vụ:** admin chỉnh ngưỡng/trọng số/bật tắt, xem lịch sử và tạo luật mới từ hai mẫu điều kiện số tiền. Lưu sinh phiên bản, không sửa kết quả quá khứ; cần kiểm định lại khi đổi cấu hình.
10. **Quản lý mô hình:** admin xem metadata và kích hoạt artifact đã đăng ký. Không upload mô hình tùy ý. Nếu activate thất bại, không dùng model ngẫu nhiên.
11. **Người dùng:** admin tạo tài khoản, đổi vai trò, khóa/mở hoặc reset mật khẩu >=12 ký tự; các thay đổi thu hồi token cũ. Không tự hạ quyền/khóa admin đang đăng nhập.
12. **Nhật ký/Cài đặt:** admin xem audit, chỉnh tên tổ chức và thông báo. Mỗi người chọn theme cục bộ. Theme/tùy chọn sidebar không thay đổi model. Đăng xuất ở góc phải thu hồi token trên backend.

Nếu bị lỗi API, giao diện có thông báo và nút thử lại. Chưa có dữ liệu thì hiển thị empty state, không sinh số giả. Trình duyệt, responsive và thao tác file picker cần xác minh thực địa thêm theo testing_report.
""",
    )
    write(
        Path("docs/testing_report.md"),
        f"""
# Báo cáo kiểm thử · 15/10/2026

| Kiểm tra | Kết quả | Bằng chứng |
|---|---|---|
| Python/Pipeline/API | {pytests["tests"]} tests, {pytests["failures"]} failed, {pytests["errors"]} errors | outputs/reports/pytest.xml |
| React DOM | {frontend["tests"]} tests, {frontend["failures"]} failed, {frontend["errors"]} errors | outputs/reports/frontend-tests.xml |
| HTTP/Proxy/static route | {len(smoke["checks"])} trạng thái thành công | outputs/reports/http_smoke.json |
| Notebook | Đã chạy đủ các cell, có output, không cell lỗi | main.ipynb |
| Artifact native/HDF5 | 3 model + best; kiểm tra checksum/schema/version/probability, round-trip | artifact_verification.json, training_summary.json |
| Migration SQLite | upgrade 001/002, đủ 15 bảng | database/migrations, DB local |
| MySQL | DDL biên dịch; chưa chạy kết nối/migration trên MySQL | database/schema.sql |
| TypeScript/Vite | Production build đạt | frontend/dist |
| Trực quan desktop/tablet/mobile | Chưa kiểm thử được trong browser | Browser iab không khả dụng trong phiên |
| FULL_MODE | Chưa chạy | Kết quả hiện có là FAST_MODE |

Python tests dùng CSDL SQLite memory riêng, không sửa dữ liệu demo. Kiểm tra nguồn/checksum/schema, phân chia thời gian, thay nhãn/số dư không đổi feature, dữ liệu thiếu/âm/inf/NaN/loại lạ/step lỗi, missing-history, cùng step và tương lai, disabled rules, HDF5/path tin cậy, metric consistency. Backend kiểm tra 401/403, token expiry/revocation, paging/filter/SQL injection, import file idempotent/duplicate rows/rollback invalid, predict/batch, 503 thiếu model, dashboard counts, alert assignment/note/history, rule version/template, quản lý người dùng và model activation/CORS.

React DOM dùng Vitest/jsdom, API fixtures trích từ API local thật. Đã kiểm tra đăng nhập/lỗi/hiện mật khẩu, điều hướng đủ các trang, số KPI từ API, header search, form phân tích, chỉnh/tạo luật, đổi theme/logout. Charts được cấp kích thước cố định trong test vì jsdom không có layout. Đây là kiểm thử component/hợp đồng API, **không phải kiểm thử vẽ đồ thị, responsive hoặc end-to-end browser**. UI screenshot và file picker/drag/drop thực cần kiểm tra thêm.

Lỗi đã tìm và sửa: Unicode console Windows, tham số NaN của XGBoost khi ghi JSON, JOIN dashboard mơ hồ, tìm kiếm header bỏ mất từ khóa, cú pháp TypeScript của form/cấu hình. Notebook được retry cùng thiết kế sau lỗi xuất JSON; không chọn lại tham số từ kết quả test. Cảnh báo deprecated của thư viện ghi trong log; không ngăn các kiểm tra thành công. Kiểm tra tài nguyên cuối phiên ghi nhận RAM khả dụng {environment.get("available_gb", "chưa đo")} GB; giữ FAST_MODE để tránh làm cạn RAM của máy đang dùng. Không có kết quả FULL_MODE.

## Benchmark thực đo

Chạy năm lần mỗi kích thước, ghi median/min, warm-up một mẫu. Cùng máy Windows CPU; chưa có kiểm thử tải đồng thời hay 6 triệu dòng MySQL. Bộ nhớ RSS được ghi là process benchmark, không đại diện peak RAM huấn luyện.

| Số giao dịch | Median inference native + calibration |
|---:|---:|
{chr(10).join(f"| {count} | {m['median_ms']:.4f} ms |" for count, m in benchmark["inference"].items())}

| API đọc dữ liệu qua HTTP loopback | Median |
|---|---:|
{chr(10).join(f"| `{path}` | {m['median_ms']:.3f} ms |" for path, m in benchmark["api"].items())}

Không cộng các chỉ số trên để tuyên bố SLA. Inference chưa gồm features/luật/DB/API. API GET gồm JWT, query SQLite và serialize; số đo áp dụng dữ liệu demo 12.000 dòng. Không công bố benchmark MySQL, peak RAM train hoặc tải đồng thời vì chưa đo.
""",
    )
    complete = "Hoàn thành và đã kiểm thử"
    built = "Đã xây dựng nhưng chưa kiểm thử được"
    pending = "Chưa hoàn thành"
    acceptance = [
        (
            "Dataset PaySim chính thức + metadata/checksum",
            complete,
            "6.362.620 dòng; metadata raw, SHA-256",
        ),
        (
            "main.ipynb có đầu ra và nhận xét",
            complete,
            "Notebook thực thi từ đầu đến cuối",
        ),
        ("EDA và hình xuất file", complete, "15 EDA + model plots, >=170 DPI"),
        (
            "Feature pipeline tái lập và không leakage",
            complete,
            "Split manifest + tests",
        ),
        ("LR, XGBoost, LightGBM FAST_MODE", complete, "Native/HDF5, training_summary"),
        ("FULL_MODE thực nghiệm", pending, "Có mã chạy; chưa huấn luyện FULL"),
        (
            "Rule Engine và ngưỡng validation",
            complete,
            "Unit/API tests; luật lịch sử offline chưa đánh giá",
        ),
        (
            "Đánh giá độc lập và so sánh",
            complete,
            "final_evaluation, model_comparison, FP/FN",
        ),
        (
            "HDF5 thật + loader + round-trip",
            complete,
            "h5py/native payload/hash/schema/version",
        ),
        ("Backend thực tế + JWT/RBAC", complete, "pytest + HTTP smoke"),
        (
            "MySQL migration/schema/ERD",
            built,
            "DDL MySQL biên dịch; thiếu cấu hình kết nối MySQL thực",
        ),
        ("CSDL local SQLite", complete, "Theo lựa chọn người dùng, migration và seed"),
        ("React đầy đủ trang", complete, f"Build + {frontend['tests']} ca DOM; chưa QA thị giác"),
        ("Dashboard có dữ liệu thật", complete, "12.000 mẫu PaySim, HTTP/DOM"),
        (
            "Import/export CSV, predict đơn/batch",
            complete,
            "Backend tests; file picker thực chưa kiểm tra",
        ),
        (
            "Quản lý cảnh báo, notes, assignment",
            complete,
            "API test DB riêng, DOM route",
        ),
        ("Màn hình đánh giá ML", complete, "Tải report thật, DOM route"),
        (
            "Quản lý luật/model/user/audit/settings",
            complete,
            "API + DOM theo phạm vi testing_report",
        ),
        (
            "Responsive và QA trực quan browser",
            built,
            "CSS có breakpoint, Browser không khả dụng",
        ),
        (
            "Báo cáo kiểm thử và benchmark",
            complete,
            "JUnit + HTTP smoke + benchmark.json",
        ),
        (
            "Tài liệu và script Windows",
            complete,
            "README/docs; script start/stop đã chạy thành công, HTTP smoke sau khởi động đạt",
        ),
    ]
    write(
        Path("docs/acceptance_checklist.md"),
        "# Bảng nghiệm thu\n\nTrạng thái theo bằng chứng hiện có; không gộp MySQL/browser/FULL vào hạng mục đã hoàn tất.\n\n| Hạng mục | Trạng thái | Bằng chứng / giới hạn |\n|---|---|---|\n"
        + "\n".join(f"| {a} | {b} | {c} |" for a, b, c in acceptance)
        + "\n\nCác mục “hoàn thành” có phạm vi kiểm thử ghi cụ thể trong testing_report; không khẳng định kiểm thử end-to-end trình duyệt.\n",
    )
    from backend.app.main import app

    schema = app.openapi()
    write(Path("docs/openapi.json"), json.dumps(schema, ensure_ascii=False, indent=2))
    rows = []
    for path, methods in schema["paths"].items():
        for method, operation in methods.items():
            if method not in ("get", "post", "patch", "delete"):
                continue
            admin = (
                path.startswith(("/api/users", "/api/audit"))
                or method == "patch"
                and path in ["/api/settings"]
                or method in ("patch", "post")
                and path.startswith("/api/rules")
                or path == "/api/models/activate"
            )
            auth = (
                "Công khai"
                if path in ["/api/health", "/api/auth/login"]
                else "Admin"
                if admin
                else "Admin/Analyst"
            )
            rows.append(f"| {method.upper()} | `{path}` | {auth} |")
    write(
        Path("docs/api_documentation.md"),
        """# REST API\n\nBase URL `http://127.0.0.1:8000/api`. Swagger `/docs`, schema đầy đủ [openapi.json](openapi.json). JWT Bearer, hạn 30 phút, lưu in-memory ở frontend; không cookie nên không có cookie CSRF flow. Mật khẩu Argon2, rate limit login 10/5 phút/IP trong process local. Logout/đổi quyền/reset tăng token_version. Không refresh token; hết hạn yêu cầu đăng nhập lại.\n\n| Method | Endpoint | Vai trò |\n|---|---|---|\n"""
        + "\n".join(rows)
        + """

`transactions`: page>=1, page_size<=100; q tìm mã/sender/dest, type, step_min/max, amount_min/max, risk_level, status; sort=recent/risk/amount. CSV export tối đa100.000 dòng. Import tối đa20MB/100.000 dòng, chỉ CSV, response import status/rows/source/hash. Lỗi422 không lưu một phần; cùng hash trả import trước. Dòng trùng nội dung trong một file vẫn là giao dịch riêng.

`detection/predict`: JSON `{step: 1, type: "TRANSFER", amount: 100, nameOrig: "C1", nameDest: "C2"}`. step nguyên dương, type thuộc năm loại, số tiền finite>=0. Không nhận nhãn/số dư, extra=forbid. Response transaction + prediction: ML probability, rule score, hybrid score, risk level, features/contributions, rules/config/versions, model version. Batch input `transactions: [...]` tối đa1000; phân tích bản ghi có sẵn dùng `transactions/analyze-batch` và `transaction_ids` tối đa1000.

Status alert và conclusion tách riêng; assignment kiểm tra user tồn tại/active, notes tối đa5000 ký tự. Rules chỉ các điều kiện hỗ trợ, không eval. Tạo mới từ R001/R006, mãRxxx duy nhất; bản gốc7luật có điều kiện lịch sử đã triển khai. Model activation chỉ danh sách artifact registry, kiểm tra hash/schema/version trước load.

Error: 401 phiên lỗi/hết hạn, 403 thiếu quyền, 404 không tìm thấy, 409 trùngemail/mã, 413 file lớn, 422 input/schema lỗi, 429 login rate limit, 503 thiếu model/báo cáo/registry. Lỗi500 chỉ thông báo chung, chi tiết log tại máy. SQL dùng tham số; CORS allowlist local; CSV text nguy cơ formula được escape. Không train trong request. API trả dữ liệu phân trang và không đưa toàn bộ6triệu dòng tới browser.
""",
    )
    diagrams = {
        "system_architecture": """flowchart LR
  U[Admin / Chuyên viên] --> R[React + Vite :5173]
  R -->|REST / JWT qua proxy| F[FastAPI :8000]
  F --> DB[(SQLite local / MySQL 8 cấu hình)]
  F --> M[Model HDF5 nạp một lần]
  F --> RE[Rule Engine có phiên bản]
  N[main.ipynb / pipeline] --> M
  N --> RP[Reports + Figures]
  RP --> F""",
        "data_processing": """flowchart LR
  K[Kaggle PaySim] --> C[CSV gốc + SHA256]
  C --> V[Kiểm tra schema / missing / invalid]
  V --> S[Khóa ranh giới step]
  S --> T[Train]
  S --> VA[Validation]
  S --> TE[Test giữ nguyên]
  T --> A[FAST 8% hoặc FULL]
  TE --> D[Mẫu demo 12.000 sau khóa]""",
        "ml_training": """flowchart TD
  T[Train features] --> L[Logistic Regression balanced]
  T --> X[XGBoost histogram]
  T --> G[LightGBM]
  V1[Validation tuning] --> X
  V1 --> G
  L --> C[Platt calibration trên validation calibration]
  X --> C
  G --> C
  C --> S[Chọn mô hình / alpha / ngưỡng trên validation selection]
  S --> F[Đóng băng]
  F --> E[Đánh giá test cuối]
  F --> H[Native + HDF5 + manifest]""",
        "hybrid_workflow": """flowchart LR
  I[Đầu vào] --> V[Validate]
  V --> FE[Features dùng chung]
  FE --> P[Xác suất ML hiệu chỉnh]
  V --> H[Lịch sử step trước]
  H --> R[Rule Engine]
  P --> S[Điểm ưu tiên kết hợp]
  R --> S
  S --> DB[(Prediction + cấu hình + version)]
  DB --> A[Cảnh báo nếu vượt ngưỡng]
  A --> U[Chuyên viên xác minh]""",
        "use_cases": """flowchart LR
  A[Quản trị viên] --> U[Quản lý người dùng / phiên]
  A --> C[Cấu hình luật / model / hệ thống]
  A --> AU[Xem audit]
  A --> T[Giám sát giao dịch]
  F[Chuyên viên phân tích] --> T
  F --> P[Phân tích đơn / batch / CSV]
  F --> AL[Xác minh cảnh báo / ghi chú]
  F --> E[Xem thống kê / báo cáo]
  A --> P
  A --> AL
  A --> E""",
        "sequence_detection": """sequenceDiagram
  actor U as Người dùng
  participant R as React
  participant A as FastAPI
  participant M as Model HDF5
  participant E as Rule Engine
  participant D as Database
  U->>R: Nhập giao dịch
  R->>A: POST predict + JWT
  A->>A: Validate / kiểm tra quyền
  A->>D: Lấy lịch sử có step nhỏ hơn
  A->>M: Features / predict / contributions
  M-->>A: Xác suất đã hiệu chỉnh
  A->>E: Giao dịch + lịch sử + cấu hình
  E-->>A: Điểm luật + lý do
  A->>D: Lưu transaction / prediction / alert / audit
  A-->>R: Điểm ưu tiên + giải thích
  R-->>U: Hiển thị kết quả""",
        "activity_alerts": """flowchart TD
  A[Cảnh báo mới] --> B[Phân công chuyên viên]
  B --> C[Đang xem xét]
  C --> D{Cần thêm thông tin?}
  D -->|Có| V[Cần xác minh]
  V --> N[Thêm ghi chú]
  N --> C
  D -->|Không| R[Đã xử lý]
  R --> F[Kết luận riêng: xác nhận / nhầm / chưa xác định]
  F --> X[Đã đóng]
  X --> H[Lưu history + audit]""",
        "deployment_local": """flowchart LR
  PC[Windows 10/11] --> N[Node + Vite localhost:5173]
  PC --> P[Python 3.12 venv + Uvicorn localhost:8000]
  N -->|Proxy /api| P
  P --> S[(SQLite theo lựa chọn hiện tại)]
  P -. DATABASE_URL .-> M[(MySQL 8 chưa kiểm thử)]
  P --> H[models/*.h5]
  J[Notebook CPU] --> H""",
    }
    diagrams["erd"] = (ROOT / "database/erd.mmd").read_text(encoding="utf-8")
    all_diagrams = [
        "# Kiến trúc hệ thống và sơ đồ\n\nCác sơ đồ phản ánh source hiện tại. Mermaid nguồn có thể xem trong VS Code/GitHub hỗ trợ Mermaid; chưa xuất PNG/SVG.\n"
    ]
    for name, body in diagrams.items():
        write(Path(f"docs/diagrams/{name}.mmd"), body)
        all_diagrams.append(f"## {name}\n\n```mermaid\n{body}\n```\n")
    write(Path("docs/system_architecture.md"), "\n".join(all_diagrams))
    print("Đã tạo README, 8 tài liệu, OpenAPI và 9 sơ đồ từ kết quả thực tế.")


if __name__ == "__main__":
    write_docs()
