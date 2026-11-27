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
