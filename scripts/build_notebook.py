import nbformat as nbf
from ml_pipeline.config import ROOT


def build():
    nb = nbf.v4.new_notebook()
    cells = []

    def md(text):
        cells.append(nbf.v4.new_markdown_cell(text))

    def code(text):
        cells.append(nbf.v4.new_code_cell(text))

    md(
        "# Nền tảng giám sát và cảnh báo gian lận giao dịch tài chính số\n"
        "## Rule-Based Detection kết hợp Machine Learning\n"
        "Notebook nghiên cứu tái lập · PaySim chính thức `ealaxi/paysim1` · seed **42**.\n\n"
        "**1. Giới thiệu bài toán.** Gian lận hiếm làm accuracy dễ gây hiểu nhầm. Luật cố định dễ giải thích nhưng giới hạn; "
        "ML học các mẫu thống kê. Mục tiêu là so sánh Logistic Regression, XGBoost, LightGBM và luật trên cùng phân chia "
        "thời gian; chỉ khẳng định cải thiện hybrid nếu số liệu thực sự ủng hộ. PaySim mô phỏng hành vi, không đại diện toàn bộ tài chính thực. "
        "Ngân sách cảnh báo validation tối đa 3%; chọn bằng recall, precision và PR-AUC. Không tự động chặn giao dịch."
    )
    md(
        "## 2. Thư viện và cấu hình\nMục đích: tái lập môi trường và giới hạn tài nguyên. FAST_MODE lấy ngẫu nhiên 8% train, "
        "FULL_MODE giữ toàn train. Hai chế độ dùng cùng toàn bộ validation/test và cùng ranh giới step. "
        "Đọc CSV theo chunk 200.000; chỉ giữ ma trận float32 cần thiết; các cây dùng hai luồng CPU. "
        "Thay FAST_MODE trước lần chạy đầu; kết quả test đã khóa không tự chạy lại."
    )
    code(
        "from pathlib import Path\nimport os, sys, json, importlib.metadata\n"
        "ROOT = Path.cwd()\nassert (ROOT / 'ml_pipeline').exists(), 'Chạy notebook tại gốc dự án'\n"
        "sys.path.insert(0, str(ROOT))\nos.environ['OMP_NUM_THREADS']='2'\nos.environ['MPLBACKEND']='Agg'\n"
        "import numpy as np\nimport pandas as pd\nimport psutil\nfrom IPython.display import display, Image, Markdown\n"
        "from ml_pipeline.config import *\nnp.random.seed(SEED)\npd.set_option('display.max_columns', 30)\n"
        "FAST_MODE=True\nprint('FAST_MODE:', FAST_MODE, 'RAM khả dụng GB:', round(psutil.virtual_memory().available/1e9,2))\n"
        "display(pd.DataFrame({'library':['pandas','numpy','scikit-learn','xgboost','lightgbm','h5py','shap'], 'version':[importlib.metadata.version(n) for n in ['pandas','numpy','scikit-learn','xgboost','lightgbm','h5py','shap']]}))"
    )
    md(
        "## 3. Nguồn dữ liệu và kiểm tra toàn vẹn\nMục đích: xác nhận dữ liệu thật, không dùng dữ liệu tự sinh. "
        "Phương pháp: tải Kaggle, kiểm tra schema, tính SHA-256; quét toàn bộ dữ liệu để thống kê missing, nhãn và giá trị bất hợp lệ. "
        "Giữ nguyên CSV gốc. Các bản ghi trùng thuộc tính không tự bị xóa. Thống kê trùng chi tiết chỉ trên mẫu EDA để tránh quá tải RAM."
    )
    code(
        "from scripts.download_dataset import download\nraw_path=download()\n"
        "display(pd.read_csv(raw_path,nrows=10))\nfrom ml_pipeline.data import prepare\n"
        "prepared,split=prepare(fast=FAST_MODE)\nsummary=json.loads((REPORTS/'dataset_summary.json').read_text(encoding='utf-8'))\n"
        "print('Kích thước:',summary['rows'],'dòng ×',summary['columns'],'cột')\n"
        "display(pd.read_csv(REPORTS/'data_quality_report.csv'))\n"
        "eda=pd.read_csv(PROCESSED/'eda_sample.csv')\ndisplay(eda.tail(10))\ndisplay(eda.dtypes.to_frame('dtype mẫu'))\n"
        "print('Bộ nhớ mẫu:',eda.memory_usage(deep=True).sum(),'bytes; trùng mẫu:',eda.duplicated().sum())\n"
        "display(eda.describe(include='all'))\n"
        "last_chunk=None\nfor last_chunk in pd.read_csv(raw_path,chunksize=200000): pass\ndisplay(last_chunk.tail(10))\ndel last_chunk"
    )
    md(
        "**Nhận xét kiểm tra:** Bảng missing được tính trên toàn bộ dữ liệu; thống kê mô tả, bộ nhớ và trùng lặp ghi rõ phạm vi mẫu. "
        "Pipeline từ chối dữ liệu thiếu hoặc không hợp lệ, không tự xóa các giao dịch số tiền lớn. "
        "Các nhãn và số dư chỉ phục vụ kiểm tra, EDA và đánh giá."
    )
    md(
        "## 4. Phân tích khám phá dữ liệu\nMục đích: xác định mất cân bằng, quan hệ loại giao dịch/số tiền/thời gian và hạn chế của cờ có sẵn. "
        "Phương pháp: 15 biểu đồ Matplotlib/Seaborn, >=170 DPI. Biểu đồ thống kê tổng hợp dùng toàn bộ dữ liệu; "
        "biểu đồ phân bố số tiền/tương quan dùng mẫu EDA có seed và chú thích. Mỗi biểu đồ được lưu trong outputs/figures."
    )
    code(
        "from ml_pipeline.eda import run_eda\ncaptions=run_eda()\nfor item in captions:\n"
        "    display(Image(filename=str(FIGURES/item['file'])))\n    display(Markdown('**Nhận xét:** '+item['comment']))"
    )
    md(
        "## 5. Tiền xử lý và chống rò rỉ\nMục đích: mô phỏng dữ liệu có tại thời điểm giao dịch. "
        "Chỉ dùng amount, log_amount, giờ chu kỳ, chỉ số ngày, loại giao dịch mã hóa one-hot và cờ tài khoản merchant. "
        "Không sử dụng `isFraud`, `isFlaggedFraud`, bốn số dư hoặc định danh trực tiếp. Không dùng đặc trưng lịch sử trong ML chính. "
        "Giờ chu kỳ mã hóa sin/cos thay cho giá trị giờ thô. Đây là lựa chọn thiết kế, không phải kết quả chọn bằng test. "
        "Scaler chỉ fit train cho Logistic Regression, không scale cây. Loại không biết bị từ chối rõ ràng. "
        "Chia theo số dòng tích lũy khoảng 70/15/15, không step nào giao nhau. Validation chia tiếp: tune 50%, calibration 25%, chọn ngưỡng 25%."
    )
    code(
        "from ml_pipeline.features import FEATURES, SCHEMA, features\ndisplay(pd.DataFrame(split['splits']).T)\n"
        "display(Markdown('```json\\n'+json.dumps(split,ensure_ascii=False,indent=2)+'\\n```'))\n"
        "print('Feature order:',FEATURES)\nprint('Số mẫu train thực chạy:',len(prepared['y_train']))\n"
        "assert split['splits']['train']['max_step'] < split['splits']['validation']['min_step']\n"
        "assert split['splits']['validation']['max_step'] < split['splits']['test']['min_step']"
    )
    md(
        "## 6. Rule Engine\nMục đích: baseline minh bạch và hỗ trợ điều tra. Ngưỡng R001 lấy quantile 99% số tiền mẫu train; "
        "R006 lấy quantile 90% nhóm chuyển/rút tiền mẫu train. Các luật tần suất, tổng tiền, độ lệch, nhiều đích và giờ khác lịch sử "
        "chỉ dùng step trước trong cửa sổ 24 giờ, ít nhất ba giao dịch lịch sử. Thiếu lịch sử được đánh dấu không đủ dữ liệu. "
        "Đánh giá offline chỉ dùng R001 và R006; các luật lịch sử chưa được kiểm định offline. Trọng số luật là cấu hình nghiệp vụ, "
        "không trình bày như trọng số tối ưu. Ngưỡng ra quyết định và alpha được chọn trên validation."
    )
    code(
        "rule_config=json.loads((MODELS/'rules_config.json').read_text(encoding='utf-8'))\ndisplay(pd.DataFrame(rule_config['rules']))\n"
        "from ml_pipeline.rules import evaluate_rules\ndisplay(evaluate_rules({'amount':100,'step':2,'type':'TRANSFER','nameOrig':'C1','nameDest':'C2'},rule_config['rules']))"
    )
    md(
        "## 7. Huấn luyện và chọn mô hình\nLogistic Regression với balanced class weights; XGBoost histogram và LightGBM với sqrt tỷ lệ lớp, "
        "hai ứng viên độ sâu 4/6, regularization và early stopping trên phần tuning. Không SMOTE hoặc lấy mẫu lại validation/test. "
        "Hiệu chỉnh Platt logit trên calibration riêng. Chọn mô hình cây tốt nhất bằng PR-AUC của phần validation chọn ngưỡng. "
        "Không dùng test để chọn siêu tham số, alpha hoặc ngưỡng. Thời gian và phiên bản được lưu thực tế."
    )
    code(
        "from ml_pipeline.train import train\nfinal=train(fast=FAST_MODE)\n"
        "training=json.loads((REPORTS/'training_summary.json').read_text(encoding='utf-8'))\n"
        "display(pd.DataFrame(training['training']).T)\ndisplay(pd.DataFrame(final['validation']).T)"
    )
    md(
        "## 8. Đánh giá độc lập sau đóng băng\nMục đích: đánh giá PR-AUC, recall, precision và chi phí cảnh báo, không chỉ accuracy. "
        "Test chỉ được tính sau khi chốt mô hình, calibration, alpha và ngưỡng. Ngưỡng tối đa hóa recall trong ngân sách <=3% cảnh báo "
        "trên validation; ngân sách này không được bảo đảm trên test do dịch chuyển phân bố. Báo cáo cả TP/TN/FP/FN, FPR, alerts/10k, "
        "precision@1000, recall@1000 và tổng inference ms trên test. Cờ có sẵn PaySim là baseline riêng."
    )
    code(
        "comparison=pd.read_csv(REPORTS/'model_comparison.csv')\ndisplay(comparison)\n"
        "for name in ['pr_curve.png','roc_curve.png','model_comparison.png','inference_time.png']:\n    display(Image(filename=str(FIGURES/name)))\n"
        "for name in final['test']:\n    display(Image(filename=str(FIGURES/f'confusion_{name}.png')))\n"
        "best=final['chosen_model']; m=final['test'][best]; h=final['test']['hybrid']\n"
        'display(Markdown(f\'**Kết quả thực đo:** chọn {best} theo validation. Test PR-AUC = {m["pr_auc"]:.4f}, recall = {m["recall"]:.4f}, precision = {m["precision"]:.4f}; FP = {m["fp"]}, FN = {m["fn"]}. Hybrid recall = {h["recall"]:.4f}, precision = {h["precision"]:.4f}. Không kết luận hybrid tốt hơn nếu chỉ số không hỗ trợ.\'))\n'
        "display(comparison.sort_values('recall',ascending=False)[['model','recall','fp','fn','pr_auc','inference_ms']])\n"
        "display(pd.read_csv(REPORTS/'false_positive_analysis.csv').head(10))\ndisplay(pd.read_csv(REPORTS/'false_negative_analysis.csv').head(10))\n"
        "from ml_pipeline.diagnostics import validation_diagnostics\nthreshold_diagnostics=validation_diagnostics()\n"
        "display(Image(filename=str(FIGURES/'threshold_sensitivity.png')))\ndisplay(threshold_diagnostics[['threshold','precision','recall','alerts_per_10000']])\n"
        "display(pd.read_csv(REPORTS/'errors_by_type.csv'))"
    )
    md(
        "**Nhận xét khoa học:** Mô hình phát hiện nhiều ca nhất là hàng đứng đầu recall; cảnh báo nhầm đọc ở cột FP. "
        "Tốc độ được đo trên cùng tập test nhưng không bao gồm database/API/rules. Feature bị bỏ sót và cảnh báo sai được xuất thành CSV "
        "để khảo sát; không sử dụng các lỗi test để chỉnh lại mô hình. Ngưỡng thay đổi có thể tăng recall cùng lúc tăng FP. "
        "Không thể ngoại suy thành hiệu quả phát hiện gian lận trong môi trường ngân hàng thực."
    )
    md(
        "## 9. Hybrid Risk Engine\nĐiểm ưu tiên = alpha × xác suất ML đã hiệu chỉnh ×100 + (1-alpha) × điểm luật. "
        "Điểm này **không phải xác suất**. Alpha chọn từ 0.5/0.65/0.8/0.9/1 trên validation; alpha=1 là kết quả hợp lệ nếu luật không bổ sung lợi ích. "
        "Mức ưu tiên hiển thị là cấu hình vận hành; cảnh báo dựa vào ngưỡng validation. Luật đã chỉnh sửa hoặc luật lịch sử cần kiểm định riêng. "
        "Không tự động chặn hoặc chuyển tiền thật."
    )
    code(
        "thresholds=json.loads((MODELS/'risk_thresholds.json').read_text(encoding='utf-8'))\ndisplay(thresholds)\n"
        "display(Image(filename=str(FIGURES/'hybrid_alpha_validation.png')))"
    )
    md(
        "## 10. Giải thích mô hình\nFeature importance của mô hình được chọn, SHAP tối đa 128 mẫu test cho mục đích mô tả sau đánh giá. "
        "Đóng góp giải thích đầu ra cây gốc, trước bước calibration; không phải nguyên nhân thực tế và không phải đóng góp vào điểm hybrid cuối. "
        "Giải thích online sử dụng cùng native tree contributions; các luật có lý do và phiên bản được lưu riêng."
    )
    code(
        "display(pd.read_csv(REPORTS/'feature_importance.csv'))\ndisplay(Image(filename=str(FIGURES/'feature_importance.png')))\n"
        "shap_report=json.loads((REPORTS/'shap_summary.json').read_text(encoding='utf-8'))\ndisplay(shap_report)\n"
        "if (FIGURES/'shap_summary.png').exists(): display(Image(filename=str(FIGURES/'shap_summary.png')))"
    )
    md(
        "## 11. Artifact, kiểm thử và kết luận\nHDF5 được tạo bằng h5py chứa native UBJ/TXT hoặc hệ số LR cùng scaler, calibration, schema, "
        "hash, threshold manifest và phiên bản thư viện; không pickle. So sánh dự đoán trước/sau đóng gói atol=1e-6, rtol=1e-5. "
        "Backend load một lần từ registry tin cậy. Mô hình thiếu trả 503, không tạo điểm ngẫu nhiên. "
        "Dữ liệu demo là 12.000 mẫu ngẫu nhiên từ test sau khóa; chỉ dùng trình diễn, không tối ưu lại. Nhãn thật không được đưa vào suy luận."
    )
    code(
        "from scripts.verify_models import verify\ndisplay(verify())\n"
        "print('Báo cáo:', sorted(p.name for p in REPORTS.iterdir()))\n"
        "display(Markdown('**Giới hạn:** '+'; '.join(final['limitations'])))\n"
        "print('Notebook đã chạy hết. Kết quả có phạm vi FAST_MODE/FULL_MODE như metadata; không thay thế đánh giá thực địa.')"
    )
    nb.cells = cells
    nb.metadata = {
        "kernelspec": {
            "display_name": "Python 3.12 (VaultGuard)",
            "language": "python",
            "name": "python3",
        },
        "language_info": {"name": "python", "version": "3.12"},
    }
    nbf.write(nb, ROOT / "main.ipynb")
    print("Đã tạo main.ipynb.")


if __name__ == "__main__":
    build()
