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
