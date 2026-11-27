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
.\.venv\Scripts\python.exe -X utf8 -m pip install -r requirements-lock.txt
npm.cmd --prefix frontend ci
.\.venv\Scripts\python.exe -X utf8 -m scripts.init_local
.\.venv\Scripts\python.exe -X utf8 -m scripts.download_dataset
.\.venv\Scripts\python.exe -X utf8 -m nbconvert --to notebook --execute main.ipynb --inplace --ExecutePreprocessor.timeout=3600
.\.venv\Scripts\python.exe -X utf8 -m alembic upgrade head
.\.venv\Scripts\python.exe -X utf8 -m scripts.seed_demo
```

Hoặc chạy `setup.bat`, script kiểm tra công cụ, cài thư viện, tải dữ liệu, chạy notebook và seed. `requirements-lock.txt` khóa môi trường đã chạy; hai tệp requirements gốc mô tả nhóm thư viện. Không dùng Python 3.14 cho môi trường này. Các lệnh dùng `-X utf8` để tránh lỗi bảng mã Windows; dùng `npm.cmd` khi PowerShell chặn `npm.ps1`.

## Dữ liệu và nghiên cứu đã thực hiện

- Nguồn chính thức: [Kaggle · ealaxi/paysim1](https://www.kaggle.com/datasets/ealaxi/paysim1).
- CSV gốc: **6,362,620 giao dịch, 11 cột**, 493,534,783 bytes. Giữ nguyên trong `data/raw/`.
- SHA-256: `16910f90577b0d981bf8ff289714510bb89bc71bff7d3f220f024e287e4eea6b`. `data/raw/metadata.json` lưu nguồn, ngày xác minh và nội dung chính xác theo hash.
- [main.ipynb](main.ipynb) đã chạy đầy đủ, có đầu ra, nhận xét tiếng Việt và 15 biểu đồ EDA >=170 DPI. Biểu đồ mẫu và thống kê toàn bộ được ghi rõ phạm vi.
- Lần chạy thực tế: **FAST_MODE**, train lấy Bernoulli 8% với seed 42; validation/test nguyên vẹn. Không có kết quả FULL_MODE được công bố.
- Train/validation/test không trùng step. Validation tách ba phần: early stopping, calibration, chọn ngưỡng. Chọn mô hình cây bằng PR-AUC validation.
- Mô hình được chọn: **lightgbm**, hybrid alpha **0.5**, ngưỡng cảnh báo **20.0733/100**.
- Web đã nhập **12,000** mẫu PaySim ngẫu nhiên từ test sau khóa mô hình và sinh **241** cảnh báo lúc kiểm tra. Đây là phạm vi demo, không phải toàn bộ dữ liệu nghiên cứu. Giao dịch nhập tay không được nhận là PaySim gốc.

| Tập | Step | Số giao dịch | Ca gian lận |
|---|---:|---:|---:|
| train | 1–323 | 4,463,587 | 3,643 |
| validation | 324–378 | 980,416 | 564 |
| test | 379–743 | 918,617 | 4,006 |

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

Kết quả xác minh: **34/34 ca Python**, **12/12 ca React DOM**, **28 kiểm tra HTTP/static route**. Báo cáo chi tiết và giới hạn ở [docs/testing_report.md](docs/testing_report.md). Chưa xác minh trực quan responsive trong trình duyệt vì kết nối Browser của phiên không khả dụng.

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
| `python` không có trong PATH | Dùng `.venv\Scripts\python.exe`; tạo venv bằng `py -3.12`. |
| PowerShell chặn npm | Dùng `npm.cmd`, không cần đổi policy hệ thống. |
| Lỗi ký tự tiếng Việt | Thêm `-X utf8` vào lệnh Python; script đã cấu hình. |
| Kaggle yêu cầu xác thực | Lấy token trong Kaggle Settings > API. Lưu `%USERPROFILE%/.kaggle/kaggle.json` có quyền đọc riêng, hoặc biến môi trường được CLI hỗ trợ. Không lưu token trong repo. Chạy lại download. |
| MySQL access denied | Kiểm tra user, password đã URL-encode, port 3306 và quyền DB; giữ SQLite trong lúc xử lý. |
| Model 503 / lệch version | Chạy notebook, `scripts.verify_models`; dùng `requirements-lock.txt`, không đổi tên pkl thành h5. |
| Cổng đang bận | Dừng đúng tiến trình của dự án qua `stop_all.bat`; không tắt chương trình khác. |
| Không đăng nhập được | Đọc tài khoản `.runtime/local-account.txt`; phiên 30 phút, token giữ trong bộ nhớ nên tải lại trang cần đăng nhập lại. |
| Trợ lý AI báo thiếu khóa | Điền `GEMINI_API_KEY` (và tùy chọn `GEMINI_MODEL`) trong `.env` cục bộ; không commit `.env`. |
| Backend không lên | Xem `.runtime/backend-error.log`, chạy migration và kiểm tra `.env`. |
| Dashboard trống | Kiểm tra bộ lọc và `scripts.seed_demo`; không nhập toàn bộ 6 triệu dòng chỉ để demo. |

Các tài liệu: [Kiến trúc](docs/system_architecture.md) · [ML pipeline](docs/ml_pipeline.md) · [API](docs/api_documentation.md) · [Hướng dẫn người dùng](docs/user_manual.md) · [Nghiệm thu](docs/acceptance_checklist.md).
