# REST API

Base URL `http://127.0.0.1:8000/api`. Swagger `/docs`, schema đầy đủ [openapi.json](openapi.json). JWT Bearer, hạn 30 phút, lưu in-memory ở frontend; không cookie nên không có cookie CSRF flow. Mật khẩu Argon2, rate limit login 10/5 phút/IP trong process local. Logout/đổi quyền/reset tăng token_version. Không refresh token; hết hạn yêu cầu đăng nhập lại.

| Method | Endpoint | Vai trò |
|---|---|---|
| GET | `/api/health` | Công khai |
| POST | `/api/auth/login` | Công khai |
| GET | `/api/auth/me` | Admin/Analyst |
| POST | `/api/auth/logout` | Admin/Analyst |
| GET | `/api/transactions` | Admin/Analyst |
| GET | `/api/transactions/export` | Admin/Analyst |
| POST | `/api/transactions/import` | Admin/Analyst |
| GET | `/api/imports` | Admin/Analyst |
| GET | `/api/transactions/{transaction_id}` | Admin/Analyst |
| POST | `/api/transactions/analyze-batch` | Admin/Analyst |
| POST | `/api/detection/predict` | Admin/Analyst |
| POST | `/api/detection/predict-batch` | Admin/Analyst |
| GET | `/api/dashboard` | Admin/Analyst |
| GET | `/api/alerts` | Admin/Analyst |
| GET | `/api/alerts/export` | Admin/Analyst |
| GET | `/api/alerts/{alert_id}` | Admin/Analyst |
| PATCH | `/api/alerts/{alert_id}` | Admin/Analyst |
| POST | `/api/alerts/{alert_id}/notes` | Admin/Analyst |
| GET | `/api/rules` | Admin/Analyst |
| POST | `/api/rules` | Admin |
| PATCH | `/api/rules/{rule_id}` | Admin |
| GET | `/api/rules/{rule_id}/history` | Admin/Analyst |
| GET | `/api/models` | Admin/Analyst |
| GET | `/api/models/evaluation` | Admin/Analyst |
| POST | `/api/models/activate` | Admin |
| GET | `/api/team` | Admin/Analyst |
| GET | `/api/users` | Admin |
| POST | `/api/users` | Admin |
| PATCH | `/api/users/{user_id}` | Admin |
| GET | `/api/audit` | Admin |
| GET | `/api/settings` | Admin/Analyst |
| PATCH | `/api/settings` | Admin |
| GET | `/api/reports/evaluation` | Admin/Analyst |
| POST | `/api/chat` | Admin/Analyst |

`transactions`: page>=1, page_size<=100; q tìm mã/sender/dest, type, step_min/max, amount_min/max, risk_level, status; sort=recent/risk/amount. CSV export tối đa100.000 dòng. Import tối đa20MB/100.000 dòng, chỉ CSV, response import status/rows/source/hash. Lỗi422 không lưu một phần; cùng hash trả import trước. Dòng trùng nội dung trong một file vẫn là giao dịch riêng.

`detection/predict`: JSON `{step: 1, type: "TRANSFER", amount: 100, nameOrig: "C1", nameDest: "C2"}`. step nguyên dương, type thuộc năm loại, số tiền finite>=0. Không nhận nhãn/số dư, extra=forbid. Response transaction + prediction: ML probability, rule score, hybrid score, risk level, features/contributions, rules/config/versions, model version. Batch input `transactions: [...]` tối đa1000; phân tích bản ghi có sẵn dùng `transactions/analyze-batch` và `transaction_ids` tối đa1000.

`chat`: JSON `{message, alert_id?, transaction_id?, history?}` (`message` tối đa 1000 ký tự). Backend tổng hợp thống kê/cảnh báo/luật/đặc trưng từ DB qua SQLAlchemy/pandas rồi gửi context rút gọn tới Gemini API (`GEMINI_API_KEY`, `GEMINI_MODEL` trong `.env`). Thiếu key trả 503, hết quota trả 429, timeout trả 504.

Status alert và conclusion tách riêng; assignment kiểm tra user tồn tại/active, notes tối đa5000 ký tự. Rules chỉ các điều kiện hỗ trợ, không eval. Tạo mới từ R001/R006, mãRxxx duy nhất; bản gốc7luật có điều kiện lịch sử đã triển khai. Model activation chỉ danh sách artifact registry, kiểm tra hash/schema/version trước load.

Error: 401 phiên lỗi/hết hạn, 403 thiếu quyền, 404 không tìm thấy, 409 trùngemail/mã, 413 file lớn, 422 input/schema lỗi, 429 login rate limit, 503 thiếu model/báo cáo/registry. Lỗi500 chỉ thông báo chung, chi tiết log tại máy. SQL dùng tham số; CORS allowlist local; CSV text nguy cơ formula được escape. Không train trong request. API trả dữ liệu phân trang và không đưa toàn bộ6triệu dòng tới browser.
