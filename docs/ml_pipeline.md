# Quy trình dữ liệu và Machine Learning

`download_dataset` tải PaySim công khai từ Kaggle; khi cần xác thực, hướng dẫn token an toàn và không sinh dữ liệu thay thế. CSV gốc không ghi đè. Checksum xác định nội dung nguồn. `prepare` đọc chunk 200.000, thống kê toàn bộ 11 cột, missing, giá trị bất hợp lệ và phân bố step/type/label; lỗi thì dừng để xử lý theo chính sách rõ ràng.

Ranh giới 70/15/15 được xác định từ tích lũy số dòng theo step và lưu trước fit. Cả FAST/FULL dùng cùng toàn bộ validation/test. FAST chỉ Bernoulli-sample 8% train, seed 42; không tăng mẫu gian lận để trình bày như tỷ lệ tự nhiên. Validation chia theo step: tuning 50%, calibration 25%, threshold selection 25%. Không có step giao nhau. Ma trận float32, LR scaler fit train; one-hot cố định, loại lạ bị từ chối.

Đặc trưng chung ở `ml_pipeline/features.py`: amount/log_amount, hour sin/cos, day_index, merchant flag và năm biến type. Bốn số dư có thể bị ảnh hưởng khi gian lận bị hủy trong mô phỏng; loại khỏi mô hình chính. ID gửi/nhận không được học thuộc. Lịch sử không nằm trong mô hình chính nên không có quy ước missing lịch sử ML không nhất quán.

LR balanced; XGBoost/LightGBM dùng sqrt(negative/positive) và hai ứng viên max_depth 4/6. Early stopping trên tuning. Platt fit logit trên calibration; không fit calibration/test lẫn nhau. Chọn cây bằng PR-AUC phần validation selection. Chọn ngưỡng tối đa recall trong ngân sách 3%, hòa chọn precision. Alpha từ .5/.65/.8/.9/1, chọn theo validation. Test sau đóng băng, không chọn lại sau test.

Rule Engine: R001 quantile .99 số tiền mẫu train; R006 quantile .9 nhóm TRANSFER/CASH_OUT mẫu train. R002–R005/R007 dùng lịch sử cùng sender trong [step-24, step), cần >=3 dòng. Các giao dịch cùng step không được coi là quá khứ. Không có lịch sử không phát sinh điểm. R002 xét các step thuộc giờ trước, R003 tổng 24 step, R004 lệch trung bình, R005 số đích, R007 khoảng cách giờ tròn. Trọng số là cấu hình nghiệp vụ; alpha/ngưỡng được kiểm định, không giả định trọng số luật đã tối ưu. Luật mới chỉ từ hai điều kiện số tiền có sẵn, không eval.

Artifact HDF5 thật chứa payload UBJ/TXT/JSON hệ số LR, metadata JSON, schema, calibration, threshold, phiên bản thư viện và checksum payload. Registry ghi checksum cả tệp. Loader từ chối file ngoài models, sai schema, kiểu hoặc version. Round-trip atol=1e-6, rtol=1e-5. Không unpickle. `scripts.package_models` hoàn thiện metadata triển khai, cập nhật registry và kiểm tra; việc lưu native/HDF5 ban đầu diễn ra cùng fit để đối chiếu đối tượng gốc.

Backend load artifact một lần ở lifespan, giữ tham chiếu mô hình/ngưỡng nhất quán trong mỗi batch khi admin đổi mô hình. Không fit trong API. Mô hình phụ dùng alpha=1 và ngưỡng ML riêng đã chọn trên validation. Kết quả cũ không bị chấm lại ngầm; API phân tích batch idempotent cho giao dịch đã có prediction. Phiên bản luật và toàn bộ cấu hình lúc quyết định nằm trong prediction.details để truy vết.

Mẫu demo chọn 12.000 dòng bằng random-key reservoir seed 42 trên test sau khóa. CSV ghi source_row gốc, metadata và nhãn đối chiếu. Dashboard chỉ thống kê những giao dịch thực sự đã nhập. ML/decision APIs không trả isFraud và cấm thêm nhãn trong input. Giao dịch nhập tay tách nguồn qua import_id=null. Test unit dùng dữ liệu điều kiện nhỏ hoặc mẫu PaySim, không được nhập vào demo.
