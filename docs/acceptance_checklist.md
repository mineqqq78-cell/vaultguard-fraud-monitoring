# Bảng nghiệm thu

Trạng thái theo bằng chứng hiện có; không gộp MySQL/browser/FULL vào hạng mục đã hoàn tất.

| Hạng mục | Trạng thái | Bằng chứng / giới hạn |
|---|---|---|
| Dataset PaySim chính thức + metadata/checksum | Hoàn thành và đã kiểm thử | 6.362.620 dòng; metadata raw, SHA-256 |
| main.ipynb có đầu ra và nhận xét | Hoàn thành và đã kiểm thử | Notebook thực thi từ đầu đến cuối |
| EDA và hình xuất file | Hoàn thành và đã kiểm thử | 15 EDA + model plots, >=170 DPI |
| Feature pipeline tái lập và không leakage | Hoàn thành và đã kiểm thử | Split manifest + tests |
| LR, XGBoost, LightGBM FAST_MODE | Hoàn thành và đã kiểm thử | Native/HDF5, training_summary |
| FULL_MODE thực nghiệm | Chưa hoàn thành | Có mã chạy; chưa huấn luyện FULL |
| Rule Engine và ngưỡng validation | Hoàn thành và đã kiểm thử | Unit/API tests; luật lịch sử offline chưa đánh giá |
| Đánh giá độc lập và so sánh | Hoàn thành và đã kiểm thử | final_evaluation, model_comparison, FP/FN |
| HDF5 thật + loader + round-trip | Hoàn thành và đã kiểm thử | h5py/native payload/hash/schema/version |
| Backend thực tế + JWT/RBAC | Hoàn thành và đã kiểm thử | pytest + HTTP smoke |
| MySQL migration/schema/ERD | Đã xây dựng nhưng chưa kiểm thử được | DDL MySQL biên dịch; thiếu cấu hình kết nối MySQL thực |
| CSDL local SQLite | Hoàn thành và đã kiểm thử | Theo lựa chọn người dùng, migration và seed |
| React đầy đủ trang | Hoàn thành và đã kiểm thử | Build + 12 ca DOM; chưa QA thị giác |
| Dashboard có dữ liệu thật | Hoàn thành và đã kiểm thử | 12.000 mẫu PaySim, HTTP/DOM |
| Import/export CSV, predict đơn/batch | Hoàn thành và đã kiểm thử | Backend tests; file picker thực chưa kiểm tra |
| Quản lý cảnh báo, notes, assignment | Hoàn thành và đã kiểm thử | API test DB riêng, DOM route |
| Màn hình đánh giá ML | Hoàn thành và đã kiểm thử | Tải report thật, DOM route |
| Quản lý luật/model/user/audit/settings | Hoàn thành và đã kiểm thử | API + DOM theo phạm vi testing_report |
| Responsive và QA trực quan browser | Đã xây dựng nhưng chưa kiểm thử được | CSS có breakpoint, Browser không khả dụng |
| Báo cáo kiểm thử và benchmark | Hoàn thành và đã kiểm thử | JUnit + HTTP smoke + benchmark.json |
| Tài liệu và script Windows | Hoàn thành và đã kiểm thử | README/docs; script start/stop đã chạy thành công, HTTP smoke sau khởi động đạt |

Các mục “hoàn thành” có phạm vi kiểm thử ghi cụ thể trong testing_report; không khẳng định kiểm thử end-to-end trình duyệt.
