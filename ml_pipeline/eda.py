import json
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
import pandas as pd
from ml_pipeline.config import *


def run_eda():
    sample = pd.read_csv(PROCESSED / "eda_sample.csv")
    summary = json.loads((REPORTS / "dataset_summary.json").read_text(encoding="utf-8"))
    sns.set_theme(
        style="whitegrid",
        palette=["#2563EB", "#EF4444", "#10B981", "#F59E0B", "#64748B"],
    )
    plt.rcParams.update(
        {
            "figure.figsize": (9, 5),
            "font.family": "DejaVu Sans",
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )
    captions = []

    def save(name, title, note):
        plt.title(title, loc="left", weight="bold", pad=18)
        plt.tight_layout()
        plt.savefig(FIGURES / f"{name}.png", dpi=170, bbox_inches="tight")
        plt.close()
        captions.append({"file": name + ".png", "title": title, "comment": note})

    counts = [summary["rows"] - summary["fraud"], summary["fraud"]]
    plt.figure()
    plt.bar(["Hợp lệ", "Gian lận"], counts, color=["#2563EB", "#EF4444"])
    plt.yscale("log")
    plt.ylabel("Số giao dịch (log)")
    save(
        "fraud_distribution",
        "Phân bố nhãn trên toàn bộ PaySim",
        f"Gian lận chiếm {summary['fraud'] / summary['rows']:.4%}; accuracy cần được đọc cùng PR-AUC và recall.",
    )
    plt.figure()
    plt.pie(
        counts,
        labels=["Hợp lệ", "Gian lận"],
        autopct="%.3f%%",
        colors=["#2563EB", "#EF4444"],
    )
    save(
        "class_percentages",
        "Tỷ lệ hai lớp trên toàn bộ dữ liệu",
        "Phân bố mất cân bằng; không cân bằng validation/test.",
    )
    types = list(summary["type_counts"])
    tc = np.array([summary["type_counts"][t] for t in types])
    tf = np.array([summary["type_fraud"][t] for t in types])
    plt.figure()
    plt.bar(types, tc)
    plt.ylabel("Số giao dịch")
    save(
        "transaction_types",
        "Số giao dịch theo loại · toàn bộ dữ liệu",
        "Tần suất loại giao dịch không đồng nghĩa xác suất gian lận.",
    )
    plt.figure()
    plt.bar(types, tf, color="#EF4444")
    plt.ylabel("Số ca gian lận")
    save(
        "fraud_by_transaction_type",
        "Gian lận theo loại · toàn bộ dữ liệu",
        "Phân bố phản ánh cơ chế mô phỏng PaySim, không đại diện mọi hệ thống tài chính.",
    )
    plt.figure()
    plt.bar(types, tf / tc * 100)
    plt.ylabel("Tỷ lệ gian lận (%)")
    save(
        "fraud_rate_by_type",
        "Tỷ lệ gian lận theo loại · toàn bộ dữ liệu",
        "Tỷ lệ có điều kiện theo loại giúp so sánh các nhóm khác quy mô.",
    )
    plt.figure()
    sns.histplot(sample.amount, bins=60)
    plt.yscale("log")
    plt.xlabel("Đơn vị tiền mô phỏng PaySim")
    plt.ylabel("Số giao dịch mẫu (log)")
    save(
        "transaction_amount_distribution",
        "Phân bố số tiền · mẫu EDA",
        "Phân bố lệch phải, giá trị lớn cần được giữ để phân tích.",
    )
    plt.figure()
    sns.ecdfplot(data=sample, x="amount", hue="isFraud")
    plt.xscale("symlog")
    plt.xlabel("Giá trị (symlog, PaySim)")
    save(
        "amount_by_label",
        "So sánh giá trị theo nhãn · mẫu EDA",
        "ECDF hỗ trợ so sánh hai lớp mất cân bằng, không suy luận nhân quả.",
    )
    plt.figure()
    sns.boxplot(data=sample, x="type", y="amount", showfliers=False)
    plt.yscale("symlog")
    plt.ylabel("Giá trị (symlog, PaySim)")
    save(
        "amount_boxplot",
        "Giá trị theo loại · mẫu EDA",
        "Ẩn điểm ngoại lai chỉ để trình bày; không xóa khỏi dữ liệu.",
    )
    plt.figure()
    sns.histplot(np.log1p(sample.amount), bins=60)
    plt.xlabel("log(1 + giá trị)")
    plt.ylabel("Số giao dịch mẫu")
    save(
        "log_amount_distribution",
        "Số tiền sau biến đổi log · mẫu EDA",
        "Log giảm độ lệch của phân bố, được tạo thống nhất trong features.py.",
    )
    steps = sorted(map(int, summary["step_counts"]))
    plt.figure()
    plt.plot(steps, [summary["step_counts"][str(s)] for s in steps])
    plt.xlabel("Step (giờ mô phỏng)")
    plt.ylabel("Số giao dịch")
    save(
        "transaction_timeline",
        "Lưu lượng theo thời gian · toàn bộ dữ liệu",
        "Tần suất biến động theo step; phân chia ngẫu nhiên có thể quá lạc quan.",
    )
    plt.figure()
    plt.plot(steps, [summary["step_fraud"][str(s)] for s in steps], color="#EF4444")
    plt.xlabel("Step")
    plt.ylabel("Số ca gian lận")
    save(
        "fraud_timeline",
        "Gian lận theo thời gian · toàn bộ dữ liệu",
        "Đọc cùng lưu lượng để phân biệt số lượng và tỷ lệ gian lận.",
    )
    plt.figure(figsize=(10, 7))
    sns.heatmap(
        sample.select_dtypes("number").corr(),
        cmap="coolwarm",
        center=0,
        vmin=-1,
        vmax=1,
    )
    save(
        "numeric_correlation",
        "Tương quan biến số · mẫu EDA",
        "Số dư và nhãn chỉ xuất hiện trong EDA, bị loại khỏi mô hình chính do nguy cơ rò rỉ.",
    )
    hourly = sample.assign(hour=(sample.step - 1) % 24).groupby("hour").size()
    plt.figure()
    plt.bar(hourly.index, hourly.values)
    plt.xlabel("Giờ mô phỏng")
    plt.ylabel("Số giao dịch mẫu")
    save(
        "hourly_distribution",
        "Giao dịch theo giờ mô phỏng · mẫu EDA",
        "Giờ suy từ step, không phải timestamp thực hay múi giờ thực tế.",
    )
    plt.figure()
    sample.groupby("type").amount.agg(["mean", "median"]).plot.bar(ax=plt.gca())
    plt.ylabel("Đơn vị PaySim")
    plt.xticks(rotation=0)
    save(
        "mean_median_amount",
        "Trung bình và trung vị · mẫu EDA",
        "Khoảng cách trung bình và trung vị phản ánh mức lệch của số tiền.",
    )
    flagged = (
        sample.groupby(["isFraud", "isFlaggedFraud"])
        .size()
        .unstack(fill_value=0)
        .reindex(index=[0, 1], columns=[0, 1], fill_value=0)
    )
    plt.figure()
    sns.heatmap(flagged, annot=True, fmt="d", cmap="Blues")
    plt.xlabel("Cờ PaySim")
    plt.ylabel("Nhãn thật")
    save(
        "flagged_fraud_baseline",
        "Đối chiếu cờ có sẵn · mẫu EDA",
        "isFlaggedFraud chỉ dùng baseline; không được đưa vào đặc trưng dự đoán.",
    )
    write_json(REPORTS / "eda_captions.json", captions)
    write_json(
        REPORTS / "eda_sample_summary.json",
        {
            "rows": len(sample),
            "seed": SEED,
            "sample_duplicates": int(sample.duplicated().sum()),
            "memory_bytes": int(sample.memory_usage(deep=True).sum()),
            "full_dataset_rows": summary["rows"],
            "sampling": "2500 mẫu/chunk 200000, thống kê phân bố mô tả từ mẫu không phải thống kê đầy đủ",
        },
    )
    sample.describe(include="all").to_csv(REPORTS / "descriptive_statistics.csv")
    print(f"Đã xuất {len(captions)} biểu đồ EDA.", flush=True)
    return captions
