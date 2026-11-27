import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import {
  ArrowDownToLine,
  ArrowUpRight,
  CheckCircle2,
  FlaskConical,
  Info,
  Layers,
  Loader2,
  LockKeyhole,
  ScanLine,
  ShieldCheck,
} from "lucide-react";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  BarChart,
  Bar,
  Cell,
} from "recharts";
import { api, useData, useAuth, download, errorText } from "../api";
import type { Evaluation, Metric } from "../types";
import {
  Card,
  date,
  FEATURES,
  fmt,
  MODEL_NAMES,
  Modal,
  PageHeading,
  pct,
  QueryState,
  useToast,
} from "../components";

export default function ModelEvaluation() {
  const query = useData<Evaluation>("/models/evaluation");
  const e = query.data;
  const [selected, setSelected] = useState("");
  const name = selected || e?.chosen_model || "xgboost";
  const m = e?.test[name];
  const toast = useToast();
  async function exportReport() {
    try {
      await download("/reports/evaluation", "vaultguard-danh-gia.json");
      toast("Đã tải kết quả đánh giá thực nghiệm.");
    } catch (error) {
      toast(errorText(error), true);
    }
  }
  return (
    <>
      <PageHeading
        eyebrow="NGHIÊN CỨU & KIỂM ĐỊNH"
        title="Đánh giá mô hình"
        description="So sánh các phương pháp trên cùng tập test độc lập theo thời gian."
        actions={
          <button className="btn" onClick={exportReport}>
            <ArrowDownToLine size={16} />
            Tải kết quả
          </button>
        }
      />
      <QueryState query={query}>
        {e && m && (
          <>
            <div className="model-evaluation-banner">
              <div className="banner-symbol">
                <FlaskConical size={26} />
              </div>
              <div>
                <span className="eyebrow">
                  MÔ HÌNH ĐƯỢC CHỌN TRÊN VALIDATION
                </span>
                <h2>
                  {MODEL_NAMES[e.chosen_model]}{" "}
                  <span className="verified-pill">
                    <ShieldCheck size={12} />
                    Đã kiểm định artifact
                  </span>
                </h2>
                <p>
                  {e.mode === "FAST_MODE"
                    ? "Chế độ nhanh · 8% tập train"
                    : "Toàn bộ tập train"}{" "}
                  · Test giữ nguyên · {fmt(m.rows)} giao dịch test
                </p>
              </div>
              <div className="banner-version">
                <span>Phiên bản nghiên cứu</span>
                <strong className="mono">{e.version}</strong>
                <small>{date(e.created_at)}</small>
              </div>
            </div>
            <Card
              title="So sánh kết quả trên tập test"
              description="Ngưỡng và mô hình đã được chốt trước khi đánh giá test. Chọn một hàng để xem chi tiết."
              action={<span className="chart-tag">Dữ liệu thực đo</span>}
            >
              <div className="table-scroll">
                <table className="comparison-table">
                  <thead>
                    <tr>
                      <th>Phương pháp</th>
                      <th>Precision</th>
                      <th>Recall</th>
                      <th>F1</th>
                      <th>PR-AUC</th>
                      <th>ROC-AUC</th>
                      <th>FP / FN</th>
                      <th>Suy luận</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(e.test).map(([n, v]) => (
                      <tr
                        key={n}
                        className={name === n ? "selected-row" : ""}
                        onClick={() => setSelected(n)}
                      >
                        <td>
                          <button
                            className="table-link"
                            onClick={() => setSelected(n)}
                          >
                            <span
                              className={
                                "model-radio " + (name === n ? "checked" : "")
                              }
                            />
                            {MODEL_NAMES[n] || n}
                          </button>
                          {n === e.chosen_model && (
                            <small className="positive">
                              Mô hình cây được chọn
                            </small>
                          )}
                        </td>
                        <td>{pct(v.precision)}</td>
                        <td>{pct(v.recall)}</td>
                        <td>{fmt(v.f1, 4)}</td>
                        <td className="metric-emphasis">{fmt(v.pr_auc, 4)}</td>
                        <td>{fmt(v.roc_auc, 4)}</td>
                        <td>
                          {fmt(v.fp)} / {fmt(v.fn)}
                        </td>
                        <td>
                          {n === "rule_based" ||
                          n === "paysim_flag" ||
                          n === "hybrid"
                            ? "—"
                            : fmt(v.inference_ms, 1) + " ms"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="table-foot-note">
                <Info size={13} />
                Thời gian suy luận trên toàn tập test, không gồm API, DB và bộ
                luật. “—” là chưa đo riêng, không phải 0 ms.
              </p>
            </Card>
            <div className="evaluation-selector">
              <h2>
                Phân tích chi tiết <span>{MODEL_NAMES[name]}</span>
              </h2>
              <select
                aria-label="Mô hình đánh giá"
                value={name}
                onChange={(event) => setSelected(event.target.value)}
              >
                {Object.keys(e.test).map((n) => (
                  <option value={n} key={n}>
                    {MODEL_NAMES[n]}
                  </option>
                ))}
              </select>
            </div>
            <div className="analytics-grid three">
              <Card title="Ma trận nhầm lẫn" description="Nhãn thật × dự đoán">
                <div className="confusion-matrix">
                  <span />
                  <span>Dự đoán hợp lệ</span>
                  <span>Dự đoán gian lận</span>
                  <span>Hợp lệ</span>
                  <div className="cm-good">
                    <strong>{fmt(m.tn)}</strong>
                    <small>TN</small>
                  </div>
                  <div className="cm-bad">
                    <strong>{fmt(m.fp)}</strong>
                    <small>FP</small>
                  </div>
                  <span>Gian lận</span>
                  <div className="cm-bad">
                    <strong>{fmt(m.fn)}</strong>
                    <small>FN</small>
                  </div>
                  <div className="cm-good">
                    <strong>{fmt(m.tp)}</strong>
                    <small>TP</small>
                  </div>
                </div>
              </Card>
              <Card
                title="Đường Precision–Recall"
                description={`PR-AUC: ${fmt(m.pr_auc, 4)} · ${MODEL_NAMES[name]}`}
              >
                <div className="secondary-chart">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart
                      data={e.curves[name].recall.map((r, i) => ({
                        recall: r,
                        precision: e.curves[name].precision[i],
                      }))}
                      margin={{ left: -20, right: 15, top: 12, bottom: 8 }}
                    >
                      <CartesianGrid strokeDasharray="3 5" />
                      <XAxis
                        dataKey="recall"
                        type="number"
                        domain={[0, 1]}
                        tick={{ fontSize: 10 }}
                        tickFormatter={(v) => fmt(v, 1)}
                      />
                      <YAxis domain={[0, 1]} tick={{ fontSize: 10 }} />
                      <Tooltip />
                      <Line
                        dataKey="precision"
                        name="Precision"
                        stroke="#2563eb"
                        strokeWidth={2}
                        dot={false}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </Card>
              <Card
                title="Đường ROC"
                description={`ROC-AUC: ${fmt(m.roc_auc, 4)} · ${MODEL_NAMES[name]}`}
              >
                <div className="secondary-chart">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart
                      data={e.curves[name].fpr.map((v, i) => ({
                        fpr: v,
                        tpr: e.curves[name].tpr[i],
                      }))}
                      margin={{ left: -20, right: 15, top: 12, bottom: 8 }}
                    >
                      <CartesianGrid strokeDasharray="3 5" />
                      <XAxis
                        dataKey="fpr"
                        type="number"
                        domain={[0, 1]}
                        tick={{ fontSize: 10 }}
                      />
                      <YAxis domain={[0, 1]} tick={{ fontSize: 10 }} />
                      <Tooltip />
                      <Line
                        dataKey="tpr"
                        name="True Positive Rate"
                        stroke="#10b981"
                        strokeWidth={2}
                        dot={false}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </Card>
            </div>
            <div className="analytics-grid">
              <Card
                title="Độ quan trọng đặc trưng"
                description={
                  "Mô hình được chọn: " + MODEL_NAMES[e.chosen_model]
                }
              >
                <div className="feature-chart">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={e.feature_importance.slice(0, 8)}
                      layout="vertical"
                      margin={{ left: 0, right: 35 }}
                    >
                      <XAxis type="number" hide />
                      <YAxis
                        type="category"
                        dataKey="feature"
                        width={145}
                        tickFormatter={(v) => FEATURES[v] || v}
                        tick={{ fontSize: 10 }}
                        axisLine={false}
                        tickLine={false}
                      />
                      <Tooltip
                        labelFormatter={(v) => FEATURES[String(v)] || v}
                      />
                      <Bar
                        dataKey="importance"
                        name="Độ quan trọng"
                        fill="#2563eb"
                        radius={[0, 4, 4, 0]}
                        barSize={15}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </Card>
              <Card
                title="Giải thích SHAP"
                description={
                  e.shap.samples
                    ? `${e.shap.samples} mẫu · Đóng góp vào đầu ra gốc của mô hình`
                    : "Thông tin khả dụng của SHAP"
                }
              >
                {e.shap.mean_abs ? (
                  <div className="shap-list">
                    {Object.entries(e.shap.mean_abs)
                      .sort((a, b) => b[1] - a[1])
                      .slice(0, 6)
                      .map(([feature, value]) => (
                        <div key={feature}>
                          <span>{FEATURES[feature] || feature}</span>
                          <div className="progress-track">
                            <i
                              style={{
                                width:
                                  (value /
                                    Math.max(
                                      ...Object.values(e.shap.mean_abs!),
                                    )) *
                                    100 +
                                  "%",
                                background: "#8b5cf6",
                              }}
                            />
                          </div>
                          <strong>{fmt(value, 4)}</strong>
                        </div>
                      ))}
                    <p className="card-note">
                      Giá trị |SHAP| trung bình. Không phải chứng minh nguyên
                      nhân gian lận.
                    </p>
                  </div>
                ) : (
                  <p className="padded muted">
                    {e.shap.reason ||
                      "SHAP chưa khả dụng trong môi trường này."}
                  </p>
                )}
              </Card>
            </div>
            <Card
              title="Thiết kế thí nghiệm"
              description="PaySim chính thức · Không dùng nhãn, số dư hay ID tài khoản làm đặc trưng"
            >
              <div className="experiment-splits">
                {Object.entries(e.split_manifest.splits).map(([split, v]) => (
                  <div key={split}>
                    <span>
                      {split === "train"
                        ? "Huấn luyện"
                        : split === "validation"
                          ? "Kiểm định"
                          : "Kiểm thử độc lập"}
                    </span>
                    <strong>
                      {fmt(v.rows)}
                      <small>giao dịch</small>
                    </strong>
                    <p>
                      Step {v.min_step}–{v.max_step} · {fmt(v.fraud)} ca gian
                      lận
                    </p>
                  </div>
                ))}
              </div>
              <div className="experiment-notes">
                <p>
                  <LockKeyhole size={15} />
                  Test được khóa trước khi fit, không dùng để chọn mô hình hoặc
                  ngưỡng.
                </p>
                <p>
                  <Layers size={15} />
                  Hybrid alpha = {fmt(e.alpha, 2)}. Điểm tổng hợp là điểm ưu
                  tiên, không phải xác suất.
                </p>
                {e.limitations.map((note) => (
                  <p key={note}>
                    <Info size={15} />
                    {note}
                  </p>
                ))}
              </div>
            </Card>
          </>
        )}
      </QueryState>
    </>
  );
}

type ModelRecord = {
  id: number;
  name: string;
  version: string;
  active: boolean;
  artifact: string;
  checksum: string;
  metadata_json: {
    training_rows: number;
    training_seconds: number;
    created_at: string;
    library: string;
    library_version: string;
    feature_schema: { features: string[] };
    calibration: unknown;
  };
};
export function ModelManagement() {
  const query = useData<{
    items: ModelRecord[];
    active: string;
    loaded: boolean;
    error: string | null;
  }>("/models");
  const { user } = useAuth(),
    toast = useToast(),
    client = useQueryClient();
  const [detail, setDetail] = useState<ModelRecord | null>(null),
    [activating, setActivating] = useState<string | null>(null);
  async function activate(n: string) {
    setActivating(n);
    try {
      await api.post("/models/activate", { name: n });
      client.invalidateQueries();
      toast("Đã kích hoạt mô hình " + MODEL_NAMES[n] + ".");
    } catch (e) {
      toast(errorText(e), true);
    } finally {
      setActivating(null);
    }
  }
  return (
    <>
      <PageHeading
        eyebrow="TRIỂN KHAI & PHIÊN BẢN"
        title="Quản lý mô hình"
        description="Quản lý các artifact đã đăng ký và xác minh của dự án."
      />
      <QueryState query={query}>
        <div className="model-cards">
          {query.data?.items.map((m) => (
            <Card
              key={m.name}
              className={"model-card " + (m.active ? "model-active" : "")}
            >
              <div className="model-card-top">
                <span className="model-symbol">
                  <BrainSymbol />
                </span>
                {m.active ? (
                  <span className="verified-pill">
                    <span className="live-dot" />
                    Đang hoạt động
                  </span>
                ) : (
                  <span className="neutral-pill">Đã đăng ký</span>
                )}
              </div>
              <h2>{MODEL_NAMES[m.name]}</h2>
              <p className="mono model-version">{m.version}</p>
              <dl>
                <div>
                  <dt>Dữ liệu huấn luyện</dt>
                  <dd>{fmt(m.metadata_json.training_rows)} mẫu</dd>
                </div>
                <div>
                  <dt>Thời gian huấn luyện</dt>
                  <dd>{fmt(m.metadata_json.training_seconds, 2)} giây</dd>
                </div>
                <div>
                  <dt>Định dạng artifact</dt>
                  <dd>HDF5 · native payload</dd>
                </div>
                <div>
                  <dt>Thư viện</dt>
                  <dd>
                    {m.metadata_json.library} {m.metadata_json.library_version}
                  </dd>
                </div>
              </dl>
              <div className="model-card-actions">
                <button className="btn" onClick={() => setDetail(m)}>
                  Xem metadata <ArrowUpRight size={14} />
                </button>
                <button
                  className={"btn " + (m.active ? "active-model" : "primary")}
                  disabled={m.active || !!activating || user?.role !== "admin"}
                  onClick={() => activate(m.name)}
                >
                  {activating === m.name ? (
                    <Loader2 size={15} className="spin" />
                  ) : m.active ? (
                    <CheckCircle2 size={15} />
                  ) : (
                    <ScanLine size={15} />
                  )}{" "}
                  {m.active ? "Đang sử dụng" : "Kích hoạt"}
                </button>
              </div>
            </Card>
          ))}
        </div>
      </QueryState>
      <div className="info-box">
        <ShieldCheck size={20} />
        <div>
          <strong>Artifact chỉ từ registry tin cậy</strong>
          <p>
            Hệ thống xác minh SHA-256, schema và phiên bản thư viện trước khi
            nạp. Khi chuyển sang mô hình phụ, điểm ưu tiên dùng ML với ngưỡng
            validation của chính mô hình đó. Kết quả phân tích cũ giữ nguyên để
            truy vết.
          </p>
        </div>
      </div>
      {detail && (
        <Modal
          title={"Metadata · " + MODEL_NAMES[detail.name]}
          onClose={() => setDetail(null)}
        >
          <dl className="metadata">
            <div>
              <dt>Phiên bản</dt>
              <dd className="mono">{detail.version}</dd>
            </div>
            <div>
              <dt>Artifact</dt>
              <dd className="mono">{detail.artifact}</dd>
            </div>
            <div>
              <dt>SHA-256</dt>
              <dd className="mono checksum">{detail.checksum}</dd>
            </div>
            <div>
              <dt>Thời điểm tạo</dt>
              <dd>{date(detail.metadata_json.created_at)}</dd>
            </div>
            <div>
              <dt>Thứ tự đặc trưng</dt>
              <dd>
                {detail.metadata_json.feature_schema.features.map((f) => (
                  <span key={f} className="feature-chip">
                    {FEATURES[f] || f}
                  </span>
                ))}
              </dd>
            </div>
            <div>
              <dt>Hiệu chỉnh</dt>
              <dd>Platt logit trên phần calibration riêng của validation</dd>
            </div>
          </dl>
        </Modal>
      )}
    </>
  );
}
function BrainSymbol() {
  return <Layers size={25} strokeWidth={1.6} />;
}
