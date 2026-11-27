import { useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowDownToLine,
  ArrowRight,
  ArrowUpRight,
  CheckCheck,
  ChevronDown,
  Clock3,
  Database,
  Filter,
  Info,
  ScanLine,
  ShieldAlert,
  ShieldCheck,
  SlidersHorizontal,
  WalletCards,
  RefreshCw,
} from "lucide-react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  PieChart,
  Pie,
  Cell,
  BarChart,
  Bar,
  Legend,
} from "recharts";
import { useData, download, errorText } from "../api";
import type { Dashboard as DashboardData } from "../types";
import {
  Badge,
  Card,
  Empty,
  fmt,
  LEVELS,
  Modal,
  PageHeading,
  QueryState,
  TransactionTable,
  TYPES,
  useToast,
} from "../components";
import { TransactionDrawer } from "./Transactions";

const COLORS: Record<string, string> = {
  thap: "#2563eb",
  trung_binh: "#f59e0b",
  cao: "#ef4444",
  nghiem_trong: "#a21caf",
};
export default function Dashboard({
  analytics = false,
}: {
  analytics?: boolean;
}) {
  const [type, setType] = useState(""),
    [period, setPeriod] = useState("all"),
    [risk, setRisk] = useState(""),
    [filters, setFilters] = useState(false),
    [stepMin, setStepMin] = useState(""),
    [stepMax, setStepMax] = useState(""),
    [selected, setSelected] = useState<number | null>(null);
  const toast = useToast();
  const baseline = useData<DashboardData>("/dashboard");
  const params = {
    type: type || undefined,
    risk_level: risk || undefined,
    step_min: stepMin
      ? Number(stepMin)
      : period === "24" && baseline.data?.step_max
        ? Math.max(1, baseline.data.step_max - 23)
        : undefined,
    step_max: stepMax ? Number(stepMax) : undefined,
  };
  const query = useData<DashboardData>("/dashboard", params),
    d = query.data;
  async function exportData() {
    try {
      await download("/transactions/export", "vaultguard-bao-cao.csv", params);
      toast("Đã tải báo cáo theo bộ lọc hiện tại.");
    } catch (e) {
      toast(errorText(e), true);
    }
  }
  return (
    <>
      <PageHeading
        eyebrow="TRUNG TÂM GIÁM SÁT"
        title={analytics ? "Phân tích thống kê" : "Tổng quan rủi ro"}
        description={
          analytics
            ? "Khám phá xu hướng và phân bố từ các giao dịch đã nhập."
            : "Theo dõi giao dịch, nhận diện rủi ro và chủ động xử lý cảnh báo."
        }
        actions={
          <>
            <select
              className="btn period-select"
              aria-label="Khoảng thời gian mô phỏng"
              value={period}
              onChange={(e) => {
                setPeriod(e.target.value);
                setStepMin("");
                setStepMax("");
              }}
            >
              <option value="all">Toàn bộ thời gian</option>
              <option value="24">24 step gần nhất</option>
            </select>
            <button className="btn primary" onClick={exportData}>
              <ArrowDownToLine size={16} />
              Tải báo cáo
            </button>
          </>
        }
      />
      <div className="scope-bar">
        <div>
          <span className="live-dot" />
          <span>
            Dữ liệu local <strong>PaySim / CSV</strong>
          </span>
          <span className="scope-divider" />
          <span>
            {d
              ? `${fmt(d.total_transactions)} giao dịch đã nhập`
              : "Đang kết nối dữ liệu"}
          </span>
          <span className="scope-tag">Môi trường local</span>
        </div>
        <div>
          <button
            className="text-btn"
            onClick={() => {
              query.refetch();
              baseline.refetch();
            }}
            aria-label="Làm mới dữ liệu"
          >
            <RefreshCw size={13} />
            Làm mới
          </button>
          <button
            className={
              "btn small " +
              (risk || type || stepMin || stepMax ? "active-filter" : "")
            }
            onClick={() => setFilters(true)}
          >
            <SlidersHorizontal size={14} />
            Bộ lọc
            {(risk || type || stepMin || stepMax) && (
              <span className="filter-dot" />
            )}
          </button>
        </div>
      </div>
      <QueryState query={query}>
        {d && (
          <>
            <div className="kpi-grid">
              {[
                {
                  title: "Tổng giao dịch",
                  value: fmt(d.total_transactions),
                  icon: WalletCards,
                  style: "blue",
                  note: `Step ${d.step_min ?? "—"} – ${d.step_max ?? "—"}`,
                  foot: "Trong phạm vi đã chọn",
                },
                {
                  title: "Đã phân tích",
                  value: fmt(d.analyzed),
                  icon: ScanLine,
                  style: "green",
                  note: `${fmt((d.analyzed / Math.max(1, d.total_transactions)) * 100, 1)}% tổng giao dịch`,
                  foot: "ML kết hợp luật nghiệp vụ",
                },
                {
                  title: "Giao dịch nghi vấn",
                  value: fmt(d.flagged),
                  icon: ShieldAlert,
                  style: "amber",
                  note: `Tỷ lệ cảnh báo ${fmt(d.alert_rate, 2)}%`,
                  foot: "Cần kiểm tra và xác minh",
                },
                {
                  title: "Cảnh báo đang mở",
                  value: fmt(d.open_alerts),
                  icon: Activity,
                  style: "red",
                  note: `${fmt(d.high_risk)} giao dịch rủi ro cao`,
                  foot: "Ưu tiên xử lý trong hàng đợi",
                },
              ].map((k, i) => (
                <section className="kpi-card" key={k.title}>
                  <div className="kpi-top">
                    <span>{k.title}</span>
                    <span className={"kpi-icon " + k.style}>
                      <k.icon size={19} />
                    </span>
                  </div>
                  <strong className="kpi-value">{k.value}</strong>
                  <div className="kpi-bottom">
                    <span className={i === 1 ? "positive" : "muted"}>
                      {i === 1 && <CheckCheck size={13} />} {k.note}
                    </span>
                  </div>
                  <p>{k.foot}</p>
                </section>
              ))}
            </div>
            <div className="overview-grid">
              <Card
                title="Sức khỏe giao dịch"
                description="Phân bố mức rủi ro trong phạm vi đã chọn"
                action={
                  <Link className="text-link" to="/analytics">
                    Chi tiết <ArrowUpRight size={14} />
                  </Link>
                }
                className="health-card"
              >
                <div className="health-content">
                  <div className="donut-block">
                    <div className="donut-chart">
                      <ResponsiveContainer width="100%" height="100%">
                        <PieChart>
                          <Pie
                            data={d.risk_distribution}
                            dataKey="value"
                            nameKey="name"
                            innerRadius="74%"
                            outerRadius="94%"
                            stroke="none"
                            startAngle={90}
                            endAngle={-270}
                            paddingAngle={
                              d.risk_distribution.length > 1 ? 2 : 0
                            }
                          >
                            {d.risk_distribution.map((item) => (
                              <Cell key={item.name} fill={COLORS[item.name]} />
                            ))}
                          </Pie>
                          <Tooltip
                            formatter={(value, name) => [
                              fmt(Number(value)) + " giao dịch",
                              LEVELS[String(name)] || name,
                            ]}
                          />
                        </PieChart>
                      </ResponsiveContainer>
                      <div className="donut-center">
                        <ShieldCheck size={20} />
                        <strong>
                          {fmt(d.alert_rate, 2)}
                          <small>%</small>
                        </strong>
                        <span>Tỷ lệ cảnh báo</span>
                      </div>
                    </div>
                    <div className="health-foot">
                      <span className="live-dot" />
                      {fmt(d.analyzed)} giao dịch được chấm điểm
                    </div>
                  </div>
                  <div className="contributors">
                    <div className="contributors-label">
                      Luật kích hoạt nhiều nhất <Info size={13} />
                    </div>
                    {d.top_rules.length ? (
                      d.top_rules.slice(0, 4).map((r, i) => (
                        <div className="contributor" key={r.code}>
                          <div>
                            <span title={r.name}>{r.name}</span>
                            <strong>{fmt(r.count)}</strong>
                          </div>
                          <div className="progress-track">
                            <i
                              style={{
                                width:
                                  (r.count /
                                    Math.max(1, d.top_rules[0].count)) *
                                    100 +
                                  "%",
                                background:
                                  i === 0
                                    ? "#2563eb"
                                    : i === 1
                                      ? "#60a5fa"
                                      : "#93c5fd",
                              }}
                            />
                          </div>
                        </div>
                      ))
                    ) : (
                      <p className="muted">
                        Chưa có luật kích hoạt trong phạm vi này.
                      </p>
                    )}
                    <div className="risk-key">
                      {d.risk_distribution.map((item) => (
                        <span key={item.name}>
                          <i style={{ background: COLORS[item.name] }} />
                          {LEVELS[item.name]}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              </Card>
              <Card
                title="Xu hướng giao dịch & cảnh báo"
                description="Diễn biến theo thời gian mô phỏng PaySim"
                action={
                  <span className="chart-tag">
                    <span className="live-dot" />
                    Dữ liệu đã nhập
                  </span>
                }
              >
                <div className="main-chart">
                  {d.timeline.length ? (
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart
                        data={d.timeline}
                        margin={{ top: 15, right: 5, left: -23, bottom: 5 }}
                      >
                        <defs>
                          <linearGradient
                            id="volume-fill"
                            x1="0"
                            y1="0"
                            x2="0"
                            y2="1"
                          >
                            <stop
                              offset="0%"
                              stopColor="#2563eb"
                              stopOpacity={0.15}
                            />
                            <stop
                              offset="100%"
                              stopColor="#2563eb"
                              stopOpacity={0}
                            />
                          </linearGradient>
                        </defs>
                        <CartesianGrid
                          strokeDasharray="3 5"
                          vertical={false}
                          stroke="#e9eef5"
                        />
                        <XAxis
                          dataKey="step"
                          tickFormatter={(s) => "S" + s}
                          tickLine={false}
                          axisLine={false}
                          minTickGap={25}
                          tick={{ fontSize: 10, fill: "#94a3b8" }}
                          dy={8}
                        />
                        <YAxis
                          tickLine={false}
                          axisLine={false}
                          tick={{ fontSize: 10, fill: "#94a3b8" }}
                        />
                        <YAxis yAxisId="alerts" orientation="right" hide />
                        <Tooltip
                          contentStyle={{
                            borderRadius: 10,
                            border: "1px solid #e2e8f0",
                            fontSize: 12,
                          }}
                          labelFormatter={(s) => "Step " + s}
                        />
                        <Area
                          type="monotone"
                          dataKey="transactions"
                          name="Giao dịch"
                          stroke="#2563eb"
                          fill="url(#volume-fill)"
                          strokeWidth={2.5}
                        />
                        <Area
                          type="monotone"
                          dataKey="alerts"
                          name="Cảnh báo (trục riêng)"
                          yAxisId="alerts"
                          stroke="#f59e0b"
                          fill="transparent"
                          strokeWidth={2}
                          dot={false}
                        />
                      </AreaChart>
                    </ResponsiveContainer>
                  ) : (
                    <Empty />
                  )}
                </div>
                <div className="chart-legend">
                  <span>
                    <i style={{ background: "#2563eb" }} />
                    Tổng giao dịch
                  </span>
                  <span>
                    <i style={{ background: "#f59e0b" }} />
                    Cảnh báo <small>· trục tỷ lệ riêng</small>
                  </span>
                  <span className="legend-right">1 step = 1 giờ</span>
                </div>
              </Card>
            </div>
            {!analytics && (
              <Card
                title="Giao dịch cần chú ý"
                description="Các giao dịch có cảnh báo, sắp xếp theo điểm ưu tiên"
                action={
                  <Link to="/alerts" className="text-link">
                    Xem tất cả cảnh báo <ArrowRight size={15} />
                  </Link>
                }
                className="attention-card"
              >
                <TransactionTable items={d.recent} onOpen={setSelected} />
                <div className="table-foot-note">
                  <Info size={13} />
                  Điểm rủi ro hỗ trợ ưu tiên điều tra. Kết luận gian lận cần
                  được xác minh.
                </div>
              </Card>
            )}
            <div className="analytics-grid">
              <Card
                title="Cơ cấu giao dịch"
                description="Số lượng theo loại giao dịch"
              >
                <div className="secondary-chart">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={d.type_distribution}
                      margin={{ left: -20, right: 10, bottom: 10 }}
                    >
                      <CartesianGrid strokeDasharray="3 5" vertical={false} />
                      <XAxis
                        dataKey="name"
                        tickFormatter={(v) => TYPES[v]}
                        tick={{ fontSize: 10 }}
                        axisLine={false}
                        tickLine={false}
                      />
                      <YAxis
                        tick={{ fontSize: 10 }}
                        axisLine={false}
                        tickLine={false}
                      />
                      <Tooltip labelFormatter={(v) => TYPES[String(v)]} />
                      <Bar
                        dataKey="value"
                        name="Giao dịch"
                        fill="#2563eb"
                        radius={[5, 5, 0, 0]}
                        maxBarSize={42}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </Card>
              <Card
                title="Hiệu quả xử lý cảnh báo"
                description="Trạng thái điều tra hiện tại"
              >
                <div className="status-summary">
                  {d.alert_statuses.length ? (
                    d.alert_statuses.map((s) => (
                      <div key={s.name}>
                        <Badge kind="status" value={s.name} />
                        <strong>{fmt(s.value)}</strong>
                        <div className="progress-track">
                          <i
                            style={{
                              width:
                                (s.value / Math.max(1, d.flagged)) * 100 + "%",
                            }}
                          />
                        </div>
                      </div>
                    ))
                  ) : (
                    <Empty title="Chưa có cảnh báo" />
                  )}
                </div>
              </Card>
              {analytics && (
                <Card
                  title="Tổng giá trị theo loại"
                  description="Đơn vị tiền mô phỏng PaySim"
                >
                  <div className="secondary-chart">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart
                        data={d.type_distribution}
                        margin={{ left: 0, right: 20 }}
                      >
                        <CartesianGrid strokeDasharray="3 5" vertical={false} />
                        <XAxis
                          dataKey="name"
                          tickFormatter={(v) => TYPES[v]}
                          tick={{ fontSize: 10 }}
                        />
                        <YAxis
                          tickFormatter={(v) => fmt(v / 1e6) + "tr"}
                          tick={{ fontSize: 10 }}
                        />
                        <Tooltip formatter={(v) => fmt(Number(v), 2)} />
                        <Bar
                          dataKey="amount"
                          name="Giá trị PaySim"
                          fill="#10b981"
                          radius={[5, 5, 0, 0]}
                        />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                  <p className="card-note">
                    Tổng: {fmt(d.total_amount, 2)} · Giá trị giao dịch cảnh báo:{" "}
                    {fmt(d.flagged_amount, 2)} đơn vị PaySim
                  </p>
                </Card>
              )}
            </div>
            <div className="page-footer">
              <span>
                <ShieldCheck size={13} />
                VaultGuard · Giám sát bằng dữ liệu, quyết định bằng xác minh
              </span>
              <span>
                PaySim là dữ liệu mô phỏng · Không phải giao dịch tiền thật
              </span>
            </div>
          </>
        )}
      </QueryState>
      {filters && (
        <Modal title="Bộ lọc tổng quan" onClose={() => setFilters(false)}>
          <div className="form-grid">
            <label>
              Loại giao dịch
              <select value={type} onChange={(e) => setType(e.target.value)}>
                <option value="">Tất cả giao dịch</option>
                {Object.entries(TYPES).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Mức rủi ro
              <select value={risk} onChange={(e) => setRisk(e.target.value)}>
                <option value="">Tất cả mức rủi ro</option>
                {Object.entries(LEVELS).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Từ step
              <input
                type="number"
                min="1"
                value={stepMin}
                onChange={(e) => setStepMin(e.target.value)}
              />
            </label>
            <label>
              Đến step
              <input
                type="number"
                min={stepMin || 1}
                value={stepMax}
                onChange={(e) => setStepMax(e.target.value)}
              />
            </label>
          </div>
          <div className="modal-actions">
            <button
              className="btn"
              onClick={() => {
                setType("");
                setRisk("");
                setStepMin("");
                setStepMax("");
                setPeriod("all");
              }}
            >
              Đặt lại bộ lọc
            </button>
            <button
              className="btn primary"
              onClick={() => {
                if (stepMin && stepMax && +stepMin > +stepMax) {
                  toast("Step bắt đầu phải nhỏ hơn step kết thúc.", true);
                  return;
                }
                setFilters(false);
              }}
            >
              Xem kết quả
            </button>
          </div>
        </Modal>
      )}
      {selected !== null && (
        <TransactionDrawer id={selected} onClose={() => setSelected(null)} />
      )}
    </>
  );
}
