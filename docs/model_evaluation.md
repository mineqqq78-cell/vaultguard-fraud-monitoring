# Kết quả đánh giá mô hình

Phiên bản `fast-2026-10-15T03270352` · `FAST_MODE` · kết quả đọc trực tiếp từ `outputs/reports/final_evaluation.json`. Tập test 918,617 giao dịch. Mô hình **lightgbm** được chọn từ validation, không được đổi sang mô hình có test đẹp hơn.

| Phương pháp | Precision | Recall | F1 | PR-AUC | ROC-AUC | FP | FN |
|---|---:|---:|---:|---:|---:|---:|---:|
| logistic_regression | 0.0664 | 0.4893 | 0.1170 | 0.1351 | 0.9178 | 27,551 | 2,046 |
| xgboost | 0.0634 | 0.7207 | 0.1165 | 0.3495 | 0.9495 | 42,674 | 1,119 |
| lightgbm | 0.0687 | 0.5926 | 0.1231 | 0.2853 | 0.9228 | 32,182 | 1,632 |
| rule_based | 0.0922 | 0.2639 | 0.1366 | 0.0364 | 0.7185 | 10,408 | 2,949 |
| hybrid | 0.1058 | 0.4695 | 0.1726 | 0.2886 | 0.9303 | 15,904 | 2,125 |
| paysim_flag | 1.0000 | 0.0032 | 0.0065 | 0.0076 | 0.5016 | 0 | 3,993 |

Hybrid alpha=0.5, ngưỡng 20.073342/100. Phân biệt xác suất ML đã hiệu chỉnh Platt với điểm ưu tiên kết hợp luật. Precision thấp cho thấy nhiều cảnh báo nhầm; không thể dùng điểm để kết luận gian lận. XGBoost có kết quả test khác mô hình được chọn; quy trình không đổi lựa chọn sau khi xem test. Hybrid đánh đổi precision/recall với mô hình riêng; cần đọc đồng thời FP, FN và ngân sách cảnh báo.

Tỷ lệ lớp thay đổi mạnh theo thời gian: train 0.0816%, test 0.4361%. Đây là giới hạn thực tế của thí nghiệm này; calibration và ngân sách validation không bảo đảm hiệu quả trên phân bố mới. Không đánh giá bằng accuracy đơn lẻ.

15 biểu đồ EDA trong `outputs/figures`; PR/ROC, sáu ma trận nhầm lẫn, feature importance, SHAP 128 mẫu và phân tích ngưỡng validation đã xuất. `false_positive_analysis.csv`, `false_negative_analysis.csv` và `errors_by_type.csv` hỗ trợ xem loại giao dịch khó phân biệt. Không dùng các lỗi test để chỉnh mô hình.

Thời gian suy luận toàn tập test nằm ở `model_comparison.csv`. Số 0 cho baseline/hybrid trong tệp thô nghĩa là **chưa đo riêng**, giao diện hiển thị “—”. Benchmark riêng đã đo 1/100/1.000/12.000 giao dịch, đọc `benchmark.json` để phân biệt inference thuần và HTTP.

`training_summary.json` ghi lại hai ứng viên độ sâu, tham số được chọn, class weights, số mẫu, phiên bản thư viện, thời gian fit và sai số save/load. Giá trị null trong tham số thư viện thể hiện mặc định hoặc missing=NaN đã chuẩn hóa JSON, không phải kết quả ML giả.

Mô hình chính loại toàn bộ số dư, isFraud/isFlaggedFraud và ID trực tiếp. Luật lịch sử chỉ có hiệu lực online khi có đủ dữ liệu quá khứ; chưa có đánh giá offline đầy đủ cho các luật này. Không triển khai thực nghiệm số dư gây leakage vì đây là thí nghiệm phụ tùy chọn. FULL_MODE chưa chạy. Không có khẳng định hiệu quả trên giao dịch ngân hàng thực tế.
