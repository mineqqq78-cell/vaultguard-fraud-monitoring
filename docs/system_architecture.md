# Kiến trúc hệ thống và sơ đồ

Các sơ đồ phản ánh source hiện tại. Mermaid nguồn có thể xem trong VS Code/GitHub hỗ trợ Mermaid; chưa xuất PNG/SVG.

## system_architecture

```mermaid
flowchart LR
  U[Admin / Chuyên viên] --> R[React + Vite :5173]
  R -->|REST / JWT qua proxy| F[FastAPI :8000]
  F --> DB[(SQLite local / MySQL 8 cấu hình)]
  F --> M[Model HDF5 nạp một lần]
  F --> RE[Rule Engine có phiên bản]
  N[main.ipynb / pipeline] --> M
  N --> RP[Reports + Figures]
  RP --> F
```

## data_processing

```mermaid
flowchart LR
  K[Kaggle PaySim] --> C[CSV gốc + SHA256]
  C --> V[Kiểm tra schema / missing / invalid]
  V --> S[Khóa ranh giới step]
  S --> T[Train]
  S --> VA[Validation]
  S --> TE[Test giữ nguyên]
  T --> A[FAST 8% hoặc FULL]
  TE --> D[Mẫu demo 12.000 sau khóa]
```

## ml_training

```mermaid
flowchart TD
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
  F --> H[Native + HDF5 + manifest]
```

## hybrid_workflow

```mermaid
flowchart LR
  I[Đầu vào] --> V[Validate]
  V --> FE[Features dùng chung]
  FE --> P[Xác suất ML hiệu chỉnh]
  V --> H[Lịch sử step trước]
  H --> R[Rule Engine]
  P --> S[Điểm ưu tiên kết hợp]
  R --> S
  S --> DB[(Prediction + cấu hình + version)]
  DB --> A[Cảnh báo nếu vượt ngưỡng]
  A --> U[Chuyên viên xác minh]
```

## use_cases

```mermaid
flowchart LR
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
  A --> E
```

## sequence_detection

```mermaid
sequenceDiagram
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
  R-->>U: Hiển thị kết quả
```

## activity_alerts

```mermaid
flowchart TD
  A[Cảnh báo mới] --> B[Phân công chuyên viên]
  B --> C[Đang xem xét]
  C --> D{Cần thêm thông tin?}
  D -->|Có| V[Cần xác minh]
  V --> N[Thêm ghi chú]
  N --> C
  D -->|Không| R[Đã xử lý]
  R --> F[Kết luận riêng: xác nhận / nhầm / chưa xác định]
  F --> X[Đã đóng]
  X --> H[Lưu history + audit]
```

## deployment_local

```mermaid
flowchart LR
  PC[Windows 10/11] --> N[Node + Vite localhost:5173]
  PC --> P[Python 3.12 venv + Uvicorn localhost:8000]
  N -->|Proxy /api| P
  P --> S[(SQLite theo lựa chọn hiện tại)]
  P -. DATABASE_URL .-> M[(MySQL 8 chưa kiểm thử)]
  P --> H[models/*.h5]
  J[Notebook CPU] --> H
```

## erd

```mermaid
erDiagram
    business_rules {
        int id PK
        string code
        string condition
        string name
        value description
        value threshold
        int weight
        string severity
        value enabled
        int version
        value created_at
        value updated_at
    }
    dashboard_aggregates {
        string key PK
        json value
        value created_at
        value updated_at
    }
    model_versions {
        int id PK
        string name
        string version
        string artifact
        string checksum
        value active
        json metadata_json
        value created_at
        value updated_at
    }
    roles {
        int id PK
        string name
    }
    system_settings {
        string key PK
        json value
        value created_at
        value updated_at
    }
    users {
        int id PK
        string email
        string name
        string password_hash
        int role_id FK
        value active
        int token_version
        value created_at
        value updated_at
    }
    roles ||--o{ users : role_id
    audit_logs {
        int id PK
        int user_id FK
        string action
        value detail
        value created_at
        value updated_at
    }
    users ||--o{ audit_logs : user_id
    rule_versions {
        int id PK
        int rule_id FK
        int user_id FK
        int version
        json config
        value created_at
        value updated_at
    }
    business_rules ||--o{ rule_versions : rule_id
    users ||--o{ rule_versions : user_id
    transaction_imports {
        int id PK
        string filename
        string sha256
        string status
        int rows
        value error
        int user_id FK
        string source
        value created_at
        value updated_at
    }
    users ||--o{ transaction_imports : user_id
    transactions {
        int id PK
        int import_id FK
        int source_row
        int step
        string type
        value amount
        string nameOrig
        string nameDest
        int isFraud
        string status
        value created_at
        value updated_at
    }
    transaction_imports ||--o{ transactions : import_id
    risk_predictions {
        int id PK
        int transaction_id FK
        int model_id FK
        value ml_probability
        value rule_score
        value hybrid_score
        string risk_level
        string model_version
        json details
        value created_at
        value updated_at
    }
    transactions ||--o{ risk_predictions : transaction_id
    model_versions ||--o{ risk_predictions : model_id
    fraud_alerts {
        int id PK
        int prediction_id FK
        string status
        string conclusion
        int owner_id FK
        value created_at
        value updated_at
    }
    users ||--o{ fraud_alerts : owner_id
    risk_predictions ||--o{ fraud_alerts : prediction_id
    rule_triggers {
        int id PK
        int prediction_id FK
        int rule_id FK
        int rule_version
        string reason
        value created_at
        value updated_at
    }
    business_rules ||--o{ rule_triggers : rule_id
    risk_predictions ||--o{ rule_triggers : prediction_id
    alert_histories {
        int id PK
        int alert_id FK
        int user_id FK
        value event
        value created_at
        value updated_at
    }
    users ||--o{ alert_histories : user_id
    fraud_alerts ||--o{ alert_histories : alert_id
    alert_notes {
        int id PK
        int alert_id FK
        int user_id FK
        value content
        value created_at
        value updated_at
    }
    fraud_alerts ||--o{ alert_notes : alert_id
    users ||--o{ alert_notes : user_id
```
