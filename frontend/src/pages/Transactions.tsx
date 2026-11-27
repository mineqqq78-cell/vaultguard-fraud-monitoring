import { useRef, useState, useEffect } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import {
  ArrowDownToLine,
  ArrowRight,
  CheckCircle2,
  FileUp,
  Info,
  Loader2,
  Play,
  ScanLine,
  UploadCloud,
} from "lucide-react";
import { api, download, errorText, useData } from "../api";
import type { Page, Transaction, Prediction } from "../types";
import {
  amount,
  Badge,
  Card,
  Empty,
  FEATURES,
  fmt,
  Modal,
  PageHeading,
  pct,
  QueryState,
  SearchBox,
  TransactionTable,
  Pagination,
  TYPES,
  LEVELS,
  useToast,
} from "../components";

export function PredictionResult({ prediction }: { prediction: Prediction }) {
  const p = prediction;
  return (
    <div className="prediction-result">
      <div className={"score-display " + p.risk_level}>
        <div className="score-orbit">
          <svg viewBox="0 0 120 120">
            <circle cx="60" cy="60" r="51" />
            <circle
              cx="60"
              cy="60"
              r="51"
              style={{ strokeDasharray: `${p.hybrid_score * 3.204} 320.4` }}
            />
          </svg>
          <div>
            <strong>{fmt(p.hybrid_score, 1)}</strong>
            <small>/ 100</small>
          </div>
        </div>
        <div>
          <span className="eyebrow">ĐIỂM ƯU TIÊN RỦI RO</span>
          <Badge value={p.risk_level} />
          <p>Hỗ trợ xác minh và điều tra giao dịch</p>
        </div>
      </div>
      <div className="prediction-stats">
        <div>
          <span>Xác suất ML</span>
          <strong>{pct(p.ml_probability)}</strong>
        </div>
        <div>
          <span>Điểm luật</span>
          <strong>
            {fmt(p.rule_score, 1)}
            <small> /100</small>
          </strong>
        </div>
        <div>
          <span>Trọng số ML</span>
          <strong>{pct(p.details.alpha)}</strong>
        </div>
      </div>
      <div className="detail-section">
        <h3>
          Luật được kích hoạt{" "}
          <span className="count-pill">{p.details.rules.length}</span>
        </h3>
        {p.details.rules.length ? (
          p.details.rules.map((rule: any) => (
            <div key={rule.code} className="trigger-item">
              <span>{rule.code}</span>
              <div>
                <strong>{rule.name}</strong>
                <p>{rule.reason || rule.description}</p>
                <small>
                  Phiên bản {rule.version} · Trọng số {rule.weight}
                </small>
              </div>
            </div>
          ))
        ) : (
          <p className="muted">Không có luật nào được kích hoạt.</p>
        )}
        {!!p.details.unavailable_rules.length && (
          <p className="info-inline">
            <Info size={14} />
            {p.details.unavailable_rules.join(", ")}: chưa đủ lịch sử trước giao
            dịch.
          </p>
        )}
      </div>
      <div className="detail-section">
        <h3>Yếu tố ảnh hưởng đến dự đoán</h3>
        {p.details.features.map((feature) => (
          <div className="feature-row" key={feature.feature}>
            <div>
              <strong>{FEATURES[feature.feature] || feature.feature}</strong>
              <small>Giá trị: {fmt(feature.value, 3)}</small>
            </div>
            <div className={"feature-impact " + feature.direction}>
              {feature.direction === "tang" ? "+" : ""}
              {fmt(feature.contribution, 4)}
              <span>
                {feature.direction === "tang" ? "Tăng rủi ro" : "Giảm rủi ro"}
              </span>
            </div>
          </div>
        ))}
        <p className="card-note">
          Đóng góp vào đầu ra mô hình gốc trước hiệu chỉnh xác suất; không chứng
          minh nguyên nhân gian lận.
        </p>
      </div>
      <div className="model-strip">
        <ScanLine size={17} />
        <div>
          <strong>{p.details.model}</strong>
          <span>{p.model_version}</span>
        </div>
        <CheckCircle2 size={16} />
      </div>
      <p className="info-inline">
        <Info size={15} />
        Điểm tổng hợp là điểm ưu tiên, không phải xác suất gian lận. Ngưỡng cảnh
        báo: {fmt(p.details.alert_threshold, 2)}/100.
      </p>
    </div>
  );
}

export function TransactionDrawer({
  id,
  onClose,
}: {
  id: number;
  onClose: () => void;
}) {
  const query = useData<Transaction>("/transactions/" + id);
  const tx = query.data;
  const toast = useToast();
  const client = useQueryClient();
  const [busy, setBusy] = useState(false);
  async function analyze() {
    setBusy(true);
    try {
      await api.post("/transactions/analyze-batch", { transaction_ids: [id] });
      client.invalidateQueries();
      toast("Đã phân tích giao dịch.");
    } catch (e) {
      toast(errorText(e), true);
    } finally {
      setBusy(false);
    }
  }
  return (
    <Modal title={tx?.code || "Chi tiết giao dịch"} onClose={onClose} drawer>
      <QueryState query={query}>
        {tx && (
          <>
            <div className="transaction-value">
              <TypeLabelInline type={tx.type} />
              <strong>
                {amount(tx.amount)}
                <span>đơn vị PaySim</span>
              </strong>
            </div>
            <div className="account-flow">
              <div>
                <small>Tài khoản gửi</small>
                <strong className="mono">{tx.nameOrig}</strong>
              </div>
              <ArrowRight size={18} />
              <div>
                <small>Tài khoản nhận</small>
                <strong className="mono">{tx.nameDest}</strong>
              </div>
            </div>
            <div className="detail-meta">
              <span>
                Nguồn dữ liệu
                <strong>
                  {tx.source ||
                    (tx.import_id
                      ? "Dữ liệu CSV đã nhập"
                      : "Giao dịch nhập tay")}
                </strong>
              </span>
              {tx.source_file && (
                <span>
                  Tệp / dòng dữ liệu
                  <strong>
                    {tx.source_file} · dòng {tx.source_row}
                  </strong>
                </span>
              )}
              <span>
                Thời điểm mô phỏng{" "}
                <strong>
                  Step {tx.step} · Giờ {(tx.step - 1) % 24}:00
                </strong>
              </span>
              <span>
                Trạng thái <Badge value={tx.status} kind="analysis" />
              </span>
            </div>
            {tx.prediction ? (
              <PredictionResult prediction={tx.prediction} />
            ) : (
              <div className="empty">
                <ScanLine size={32} />
                <h3>Giao dịch chưa được phân tích</h3>
                <button
                  className="btn primary"
                  disabled={busy}
                  onClick={analyze}
                >
                  {busy ? (
                    <Loader2 size={16} className="spin" />
                  ) : (
                    <Play size={16} />
                  )}
                  Phân tích rủi ro
                </button>
              </div>
            )}
            {tx.alert_id && (
              <Link
                className="btn primary full"
                to={"/alerts?open=" + tx.alert_id}
                onClick={onClose}
              >
                Mở hồ sơ cảnh báo <ArrowRight size={16} />
              </Link>
            )}
          </>
        )}
      </QueryState>
    </Modal>
  );
}
function TypeLabelInline({ type }: { type: string }) {
  return (
    <span className="overline">
      {TYPES[type]} · {type}
    </span>
  );
}

export default function Transactions() {
  const [searchParams] = useSearchParams();
  const [fromStep, setFromStep] = useState(""),
    [toStep, setToStep] = useState("");
  const [q, setQ] = useState(searchParams.get("q") || ""),
    [debounced, setDebounced] = useState(searchParams.get("q") || ""),
    [page, setPage] = useState(1),
    [type, setType] = useState(""),
    [risk, setRisk] = useState(""),
    [status, setStatus] = useState(""),
    [sort, setSort] = useState("recent"),
    [selected, setSelected] = useState<number[]>([]),
    [open, setOpen] = useState<number | null>(null),
    [importOpen, setImportOpen] = useState(false),
    [file, setFile] = useState<File | null>(null),
    [busy, setBusy] = useState(false),
    [min, setMin] = useState(""),
    [max, setMax] = useState("");
  useEffect(() => {
    setQ(searchParams.get("q") || "");
  }, [searchParams]);
  const input = useRef<HTMLInputElement>(null),
    toast = useToast(),
    client = useQueryClient();
  useEffect(() => {
    const id = setTimeout(() => {
      setDebounced(q);
      setPage(1);
    }, 300);
    return () => clearTimeout(id);
  }, [q]);
  const params = {
    q: debounced,
    page,
    page_size: 15,
    type: type || undefined,
    risk_level: risk || undefined,
    status: status || undefined,
    sort,
    amount_min: min ? +min : undefined,
    amount_max: max ? +max : undefined,
    step_min: fromStep ? +fromStep : undefined,
    step_max: toStep ? +toStep : undefined,
  };
  const query = useData<Page<Transaction>>("/transactions", params);
  const imports = useData<any[]>("/imports", {}, importOpen);
  async function exportData() {
    try {
      await download(
        "/transactions/export",
        "vaultguard-giao-dich.csv",
        params,
      );
      toast("Đã tải kết quả giao dịch.");
    } catch (e) {
      toast(errorText(e), true);
    }
  }
  async function analyze() {
    if (!selected.length) return;
    setBusy(true);
    try {
      await api.post("/transactions/analyze-batch", {
        transaction_ids: selected,
      });
      toast(
        `Đã xử lý ${selected.length} giao dịch. Kết quả cũ được giữ để truy vết.`,
      );
      setSelected([]);
      client.invalidateQueries();
    } catch (e) {
      toast(errorText(e), true);
    } finally {
      setBusy(false);
    }
  }
  async function importData() {
    if (!file) return;
    setBusy(true);
    try {
      const form = new FormData();
      form.append("file", file);
      const { data } = await api.post("/transactions/import", form);
      toast(`Đã nhập ${fmt(data.rows)} giao dịch.`);
      setImportOpen(false);
      setFile(null);
      setPage(1);
      client.invalidateQueries();
    } catch (e) {
      toast(errorText(e), true);
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <PageHeading
        eyebrow="GIÁM SÁT & TRA CỨU"
        title="Quản lý giao dịch"
        description="Tìm kiếm, phân tích và theo dõi toàn bộ giao dịch đã nhập."
        actions={
          <>
            <button className="btn" onClick={exportData}>
              <ArrowDownToLine size={16} />
              Xuất CSV
            </button>
            <button className="btn primary" onClick={() => setImportOpen(true)}>
              <FileUp size={16} />
              Nhập giao dịch
            </button>
          </>
        }
      />
      <Card>
        <div className="table-toolbar">
          <SearchBox
            value={q}
            onChange={setQ}
            placeholder="Tìm mã giao dịch, tài khoản gửi hoặc nhận…"
          />
          <select
            value={type}
            aria-label="Lọc loại giao dịch"
            onChange={(e) => {
              setType(e.target.value);
              setPage(1);
            }}
          >
            <option value="">Tất cả loại giao dịch</option>
            {Object.entries(TYPES).map(([k, v]) => (
              <option value={k} key={k}>
                {v}
              </option>
            ))}
          </select>
          <select
            value={risk}
            aria-label="Lọc rủi ro"
            onChange={(e) => {
              setRisk(e.target.value);
              setPage(1);
            }}
          >
            <option value="">Tất cả mức rủi ro</option>
            {Object.entries(LEVELS).map(([k, v]) => (
              <option value={k} key={k}>
                {v}
              </option>
            ))}
          </select>
        </div>
        <div className="table-toolbar secondary">
          <div className="inline-filters">
            <select
              value={status}
              aria-label="Trạng thái phân tích"
              onChange={(e) => {
                setStatus(e.target.value);
                setPage(1);
              }}
            >
              <option value="">Mọi trạng thái</option>
              <option value="da_phan_tich">Đã phân tích</option>
              <option value="chua_phan_tich">Chưa phân tích</option>
            </select>
            <input
              type="number"
              min="1"
              placeholder="Từ step"
              aria-label="Từ step"
              value={fromStep}
              onChange={(e) => {
                setFromStep(e.target.value);
                setPage(1);
              }}
            />
            <input
              type="number"
              min="1"
              placeholder="Đến step"
              aria-label="Đến step"
              value={toStep}
              onChange={(e) => {
                setToStep(e.target.value);
                setPage(1);
              }}
            />
            <input
              type="number"
              min="0"
              placeholder="Giá trị từ"
              aria-label="Giá trị từ"
              value={min}
              onChange={(e) => {
                setMin(e.target.value);
                setPage(1);
              }}
            />
            <span>—</span>
            <input
              type="number"
              min="0"
              placeholder="Đến"
              aria-label="Giá trị đến"
              value={max}
              onChange={(e) => {
                setMax(e.target.value);
                setPage(1);
              }}
            />
          </div>
          <select
            value={sort}
            onChange={(e) => setSort(e.target.value)}
            aria-label="Sắp xếp giao dịch"
          >
            <option value="recent">Mới nhập gần nhất</option>
            <option value="risk">Điểm rủi ro cao nhất</option>
            <option value="amount">Giá trị lớn nhất</option>
          </select>
        </div>
        {!!selected.length && (
          <div className="selection-bar">
            <span>
              Đã chọn <strong>{selected.length}</strong> giao dịch
            </span>
            <button className="text-link" disabled={busy} onClick={analyze}>
              {busy ? (
                <Loader2 size={15} className="spin" />
              ) : (
                <ScanLine size={15} />
              )}
              Phân tích đã chọn
            </button>
            <button className="text-btn" onClick={() => setSelected([])}>
              Bỏ chọn
            </button>
          </div>
        )}
        <QueryState query={query}>
          {query.data && (
            <>
              <TransactionTable
                items={query.data.items}
                onOpen={setOpen}
                selected={selected}
                onSelect={(id) =>
                  setSelected((prev) =>
                    prev.includes(id)
                      ? prev.filter((v) => v !== id)
                      : [...prev, id],
                  )
                }
              />
              <Pagination
                page={page}
                total={query.data.total}
                pageSize={15}
                onPage={setPage}
              />
            </>
          )}
        </QueryState>
      </Card>
      <p className="info-inline">
        <Info size={14} />
        Giá trị theo đơn vị mô phỏng PaySim. Mỗi dòng nhập là một giao dịch
        riêng; không gộp các dòng có cùng thuộc tính.
      </p>
      {open !== null && (
        <TransactionDrawer id={open} onClose={() => setOpen(null)} />
      )}
      {importOpen && (
        <Modal
          title="Nhập giao dịch từ CSV"
          onClose={() => !busy && setImportOpen(false)}
        >
          <p className="muted">
            Nhập tối đa 20 MB và 100.000 dòng mỗi lần. Dữ liệu sẽ được kiểm tra
            trước khi lưu.
          </p>
          <div
            className="upload-zone"
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              setFile(e.dataTransfer.files[0] || null);
            }}
          >
            <UploadCloud size={38} />
            <strong>{file?.name || "Kéo thả tệp CSV vào đây"}</strong>
            <span>
              {file
                ? fmt(file.size / 1024) + " KB"
                : "hoặc chọn tệp từ máy tính"}
            </span>
            <button className="btn" onClick={() => input.current?.click()}>
              Chọn tệp CSV
            </button>
            <input
              ref={input}
              type="file"
              accept=".csv"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              hidden
            />
          </div>
          <div className="info-box">
            <Info size={17} />
            <div>
              <strong>Định dạng yêu cầu</strong>
              <p className="mono">step, type, amount, nameOrig, nameDest</p>
              <p>
                Có thể giữ nhãn isFraud để đối chiếu trong nghiên cứu. Nhãn
                không dùng để dự đoán.
              </p>
            </div>
          </div>
          {!!imports.data?.length && (
            <div className="import-history">
              <h3>Lần nhập gần đây</h3>
              {imports.data.slice(0, 3).map((item) => (
                <div key={item.id}>
                  <FileUp size={15} />
                  <span>
                    {item.filename}
                    <small>
                      {fmt(item.rows)} giao dịch ·{" "}
                      {item.status === "hoan_thanh" ? "Đã nhập" : "Đang xử lý"}
                    </small>
                  </span>
                </div>
              ))}
            </div>
          )}
          <div className="modal-actions">
            <button
              className="btn"
              disabled={busy}
              onClick={() => setImportOpen(false)}
            >
              Hủy
            </button>
            <button
              className="btn primary"
              disabled={!file || busy}
              onClick={importData}
            >
              {busy ? (
                <Loader2 size={16} className="spin" />
              ) : (
                <FileUp size={16} />
              )}
              Kiểm tra & nhập dữ liệu
            </button>
          </div>
        </Modal>
      )}
    </>
  );
}
