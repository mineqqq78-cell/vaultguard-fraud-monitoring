# Báo cáo kiểm thử · 15/10/2026

| Kiểm tra | Kết quả | Bằng chứng |
|---|---|---|
| Python/Pipeline/API | 34 tests, 0 failed, 0 errors | outputs/reports/pytest.xml |
| React DOM | 12 tests, 0 failed, 0 errors | outputs/reports/frontend-tests.xml |
| HTTP/Proxy/static route | 28 trạng thái thành công | outputs/reports/http_smoke.json |
| Notebook | Đã chạy đủ các cell, có output, không cell lỗi | main.ipynb |
| Artifact native/HDF5 | 3 model + best; kiểm tra checksum/schema/version/probability, round-trip | artifact_verification.json, training_summary.json |
| Migration SQLite | upgrade 001/002, đủ 15 bảng | database/migrations, DB local |
| MySQL | DDL biên dịch; chưa chạy kết nối/migration trên MySQL | database/schema.sql |
| TypeScript/Vite | Production build đạt | frontend/dist |
| Trực quan desktop/tablet/mobile | Chưa kiểm thử được trong browser | Browser iab không khả dụng trong phiên |
| FULL_MODE | Chưa chạy | Kết quả hiện có là FAST_MODE |

Python tests dùng CSDL SQLite memory riêng, không sửa dữ liệu demo. Kiểm tra nguồn/checksum/schema, phân chia thời gian, thay nhãn/số dư không đổi feature, dữ liệu thiếu/âm/inf/NaN/loại lạ/step lỗi, missing-history, cùng step và tương lai, disabled rules, HDF5/path tin cậy, metric consistency. Backend kiểm tra 401/403, token expiry/revocation, paging/filter/SQL injection, import file idempotent/duplicate rows/rollback invalid, predict/batch, 503 thiếu model, dashboard counts, alert assignment/note/history, rule version/template, quản lý người dùng và model activation/CORS.

React DOM dùng Vitest/jsdom, API fixtures trích từ API local thật. Đã kiểm tra đăng nhập/lỗi/hiện mật khẩu, điều hướng đủ các trang, số KPI từ API, header search, form phân tích, chỉnh/tạo luật, đổi theme/logout. Charts được cấp kích thước cố định trong test vì jsdom không có layout. Đây là kiểm thử component/hợp đồng API, **không phải kiểm thử vẽ đồ thị, responsive hoặc end-to-end browser**. UI screenshot và file picker/drag/drop thực cần kiểm tra thêm.

Lỗi đã tìm và sửa: Unicode console Windows, tham số NaN của XGBoost khi ghi JSON, JOIN dashboard mơ hồ, tìm kiếm header bỏ mất từ khóa, cú pháp TypeScript của form/cấu hình. Notebook được retry cùng thiết kế sau lỗi xuất JSON; không chọn lại tham số từ kết quả test. Cảnh báo deprecated của thư viện ghi trong log; không ngăn các kiểm tra thành công. Kiểm tra tài nguyên cuối phiên ghi nhận RAM khả dụng 3.56 GB; giữ FAST_MODE để tránh làm cạn RAM của máy đang dùng. Không có kết quả FULL_MODE.

## Benchmark thực đo

Chạy năm lần mỗi kích thước, ghi median/min, warm-up một mẫu. Cùng máy Windows CPU; chưa có kiểm thử tải đồng thời hay 6 triệu dòng MySQL. Bộ nhớ RSS được ghi là process benchmark, không đại diện peak RAM huấn luyện.

| Số giao dịch | Median inference native + calibration |
|---:|---:|
| 1 | 0.0600 ms |
| 100 | 0.5127 ms |
| 1000 | 5.9287 ms |
| 12000 | 58.4290 ms |

| API đọc dữ liệu qua HTTP loopback | Median |
|---|---:|
| `/api/dashboard` | 142.526 ms |
| `/api/transactions?page=1&page_size=15` | 9.561 ms |
| `/api/transactions?type=TRANSFER&page_size=15` | 7.949 ms |

Không cộng các chỉ số trên để tuyên bố SLA. Inference chưa gồm features/luật/DB/API. API GET gồm JWT, query SQLite và serialize; số đo áp dụng dữ liệu demo 12.000 dòng. Không công bố benchmark MySQL, peak RAM train hoặc tải đồng thời vì chưa đo.
