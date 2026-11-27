import { useEffect, useRef, createContext, useContext, useState } from "react";
import type { ReactNode } from "react";
import {
  AlertCircle,
  ArrowDownLeft,
  ArrowUpRight,
  Check,
  ChevronLeft,
  ChevronRight,
  Loader2,
  Search,
  ShieldCheck,
  X,
  Inbox,
  RefreshCw,
} from "lucide-react";
import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { errorText } from "./api";
import type { Transaction } from "./types";

export const fmt = (n: number | undefined, maximumFractionDigits = 0) =>
  new Intl.NumberFormat("vi-VN", { maximumFractionDigits }).format(n || 0);
export const pct = (n: number) => fmt(n * 100, 2) + "%";
export const amount = (n: number) => fmt(n, 2);
export const date = (value: string) =>
  new Date(
    value.endsWith("Z") || value.includes("+") ? value : value + "Z",
  ).toLocaleString("vi-VN", {
    timeZone: "Asia/Ho_Chi_Minh",
    hour: "2-digit",
    minute: "2-digit",
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  });
export const TYPES: Record<string, string> = {
  TRANSFER: "Chuyển tiền",
  CASH_OUT: "Rút tiền",
  PAYMENT: "Thanh toán",
  CASH_IN: "Nạp tiền",
  DEBIT: "Ghi nợ",
};
export const LEVELS: Record<string, string> = {
  thap: "Thấp",
  trung_binh: "Trung bình",
  cao: "Cao",
  nghiem_trong: "Nghiêm trọng",
};
export const STATUSES: Record<string, string> = {
  moi: "Mới",
  dang_xem_xet: "Đang xem xét",
  can_xac_minh: "Cần xác minh",
  da_xu_ly: "Đã xử lý",
  da_dong: "Đã đóng",
};
export const CONCLUSIONS: Record<string, string> = {
  chua_xac_dinh: "Chưa xác định",
  gian_lan_xac_nhan: "Gian lận xác nhận",
  bao_dong_nham: "Báo động nhầm",
};
export const MODEL_NAMES: Record<string, string> = {
  logistic_regression: "Logistic Regression",
  xgboost: "XGBoost",
  lightgbm: "LightGBM",
  rule_based: "Chỉ dùng luật",
  hybrid: "Hybrid · ML + Luật",
  paysim_flag: "Cờ PaySim có sẵn",
};
export const FEATURES: Record<string, string> = {
  amount: "Giá trị giao dịch",
  log_amount: "Log giá trị",
  hour_sin: "Giờ (sin)",
  hour_cos: "Giờ (cos)",
  day_index: "Ngày mô phỏng",
  is_merchant_destination: "Đích là đơn vị bán hàng",
  type_CASH_IN: "Loại: Nạp tiền",
  type_CASH_OUT: "Loại: Rút tiền",
  type_DEBIT: "Loại: Ghi nợ",
  type_PAYMENT: "Loại: Thanh toán",
  type_TRANSFER: "Loại: Chuyển tiền",
};
const ToastContext = createContext<(message: string, error?: boolean) => void>(
  () => {},
);
export const useToast = () => useContext(ToastContext);
export function ToastProvider({ children }: { children: ReactNode }) {
  const [toast, setToast] = useState<{
    message: string;
    error: boolean;
  } | null>(null);
  useEffect(() => {
    if (!toast) return;
    const id = setTimeout(() => setToast(null), 5000);
    return () => clearTimeout(id);
  }, [toast]);
  return (
    <ToastContext.Provider
      value={(message, error = false) => setToast({ message, error })}
    >
      {children}
      <AnimatePresence>
        {toast && (
          <motion.div
            role="status"
            className={"toast " + (toast.error ? "error" : "")}
            initial={{ y: 20, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            exit={{ y: 10, opacity: 0 }}
          >
            {toast.error ? <AlertCircle size={18} /> : <Check size={18} />}
            <span>{toast.message}</span>
            <button onClick={() => setToast(null)} aria-label="Đóng thông báo">
              <X size={16} />
            </button>
          </motion.div>
        )}
      </AnimatePresence>
    </ToastContext.Provider>
  );
}
export function Logo({ compact = false }: { compact?: boolean }) {
  return (
    <span className="brand">
      <span className="brand-icon">
        <ShieldCheck size={25} strokeWidth={2} />
      </span>
      {!compact && (
        <span>
          Vault<span className="brand-accent">Guard</span>
          <small>GIÁM SÁT GIAO DỊCH THÔNG MINH</small>
        </span>
      )}
    </span>
  );
}
export function Badge({
  value,
  kind = "risk",
}: {
  value: string;
  kind?: string;
}) {
  const labels =
    kind === "status"
      ? STATUSES
      : kind === "analysis"
        ? { da_phan_tich: "Đã phân tích", chua_phan_tich: "Chưa phân tích" }
        : LEVELS;
  return (
    <span className={"badge " + value}>
      <i />
      {labels[value] || value}
    </span>
  );
}
export function Empty({
  title = "Chưa có dữ liệu",
  description = "Dữ liệu phù hợp sẽ xuất hiện tại đây.",
}: {
  title?: string;
  description?: string;
}) {
  return (
    <div className="empty">
      <span>
        <Inbox size={28} />
      </span>
      <strong>{title}</strong>
      <p>{description}</p>
    </div>
  );
}
export function Loading() {
  return (
    <div role="status" className="loading">
      <Loader2 className="spin" size={24} />
      <span>Đang tải dữ liệu…</span>
    </div>
  );
}
export function QueryState({
  query,
  children,
}: {
  query: {
    isPending: boolean;
    isError: boolean;
    error: unknown;
    refetch: () => unknown;
  };
  children: ReactNode;
}) {
  if (query.isPending) return <Loading />;
  if (query.isError)
    return (
      <div className="error-state">
        <AlertCircle size={24} />
        <h3>Không tải được dữ liệu</h3>
        <p>{errorText(query.error)}</p>
        <button className="btn" onClick={() => query.refetch()}>
          <RefreshCw size={16} />
          Thử lại
        </button>
      </div>
    );
  return <>{children}</>;
}
export function PageHeading({
  eyebrow,
  title,
  description,
  actions,
}: {
  eyebrow?: string;
  title: string;
  description: string;
  actions?: ReactNode;
}) {
  return (
    <div className="page-heading">
      <div>
        {eyebrow && <div className="eyebrow">{eyebrow}</div>}
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      <div className="heading-actions">{actions}</div>
    </div>
  );
}
export function Card({
  title,
  description,
  action,
  children,
  className = "",
}: {
  title?: string;
  description?: string;
  action?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section className={"card " + className}>
      {title && (
        <div className="card-heading">
          <div>
            <h2>{title}</h2>
            {description && <p>{description}</p>}
          </div>
          {action}
        </div>
      )}
      {children}
    </section>
  );
}
export function Modal({
  title,
  onClose,
  children,
  drawer = false,
}: {
  title: string;
  onClose: () => void;
  children: ReactNode;
  drawer?: boolean;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const reduce = useReducedMotion();
  useEffect(() => {
    const previous = document.activeElement as HTMLElement;
    const bodyOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    ref.current?.focus();
    function key(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
      if (e.key === "Tab") {
        const elements = ref.current?.querySelectorAll<HTMLElement>(
          'button,input,select,textarea,a[href],[tabindex="0"]',
        );
        if (!elements?.length) return;
        const first = elements[0],
          last = elements[elements.length - 1];
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    }
    document.addEventListener("keydown", key);
    return () => {
      document.body.style.overflow = bodyOverflow;
      document.removeEventListener("keydown", key);
      previous?.focus();
    };
  }, []);
  return (
    <div
      className={"modal-backdrop " + (drawer ? "drawer-backdrop" : "")}
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <motion.div
        ref={ref}
        tabIndex={-1}
        role="dialog"
        aria-modal="true"
        aria-label={title}
        className={"modal " + (drawer ? "drawer" : "")}
        initial={
          reduce ? {} : { opacity: 0, x: drawer ? 32 : 0, y: drawer ? 0 : 12 }
        }
        animate={{ opacity: 1, x: 0, y: 0 }}
      >
        <div className="modal-head">
          <div>
            <span className="eyebrow">VAULTGUARD</span>
            <h2>{title}</h2>
          </div>
          <button
            className="icon-btn"
            aria-label="Đóng cửa sổ"
            onClick={onClose}
          >
            <X size={20} />
          </button>
        </div>
        <div className="modal-body">{children}</div>
      </motion.div>
    </div>
  );
}
export function Pagination({
  page,
  total,
  pageSize,
  onPage,
}: {
  page: number;
  total: number;
  pageSize: number;
  onPage: (p: number) => void;
}) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  return (
    <div className="pagination">
      <span>
        Hiển thị {total ? fmt((page - 1) * pageSize + 1) : 0}–
        {fmt(Math.min(page * pageSize, total))} trên{" "}
        <strong>{fmt(total)}</strong> kết quả
      </span>
      <div>
        <button
          className="icon-btn"
          disabled={page <= 1}
          onClick={() => onPage(page - 1)}
          aria-label="Trang trước"
        >
          <ChevronLeft size={16} />
        </button>
        <span>
          Trang {page} / {pages}
        </span>
        <button
          className="icon-btn"
          disabled={page >= pages}
          onClick={() => onPage(page + 1)}
          aria-label="Trang sau"
        >
          <ChevronRight size={16} />
        </button>
      </div>
    </div>
  );
}
export function SearchBox({
  value,
  onChange,
  placeholder = "Tìm kiếm…",
}: {
  value: string;
  onChange: (v: string) => void;
  placeholder?: string;
}) {
  return (
    <div className="searchbox">
      <Search size={16} />
      <input
        aria-label={placeholder}
        placeholder={placeholder}
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
      {value && (
        <button onClick={() => onChange("")} aria-label="Xóa tìm kiếm">
          <X size={14} />
        </button>
      )}
    </div>
  );
}
export function TypeLabel({ type }: { type: string }) {
  return (
    <span className="type-label">
      <span className={"type-icon " + type}>
        {type === "CASH_IN" ? (
          <ArrowDownLeft size={15} />
        ) : (
          <ArrowUpRight size={15} />
        )}
      </span>
      {TYPES[type] || type}
    </span>
  );
}
export function RiskBar({ score }: { score: number }) {
  return (
    <div className="risk-bar">
      <span>{fmt(score, 1)}</span>
      <div>
        <i
          style={{
            width: Math.min(score, 100) + "%",
            background:
              score >= 70 ? "#ef4444" : score >= 40 ? "#f59e0b" : "#2563eb",
          }}
        />
      </div>
    </div>
  );
}
export function TransactionTable({
  items,
  onOpen,
  selected,
  onSelect,
}: {
  items: Transaction[];
  onOpen: (id: number) => void;
  selected?: number[];
  onSelect?: (id: number) => void;
}) {
  if (!items.length)
    return (
      <Empty
        title="Không có giao dịch phù hợp"
        description="Thử điều chỉnh bộ lọc hoặc nhập tệp CSV PaySim."
      />
    );
  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            {onSelect && <th aria-label="Chọn giao dịch" />}
            <th>Mã giao dịch</th>
            <th>Loại giao dịch</th>
            <th>Tài khoản gửi</th>
            <th className="right">
              Giá trị <span className="muted">(PaySim)</span>
            </th>
            <th>Điểm rủi ro</th>
            <th>Mức độ</th>
            <th />
          </tr>
        </thead>
        <tbody>
          {items.map((tx) => (
            <tr key={tx.id}>
              {onSelect && (
                <td>
                  <input
                    type="checkbox"
                    aria-label={"Chọn " + tx.code}
                    checked={selected?.includes(tx.id) || false}
                    onChange={() => onSelect(tx.id)}
                  />
                </td>
              )}
              <td>
                <button
                  className="table-link mono"
                  onClick={() => onOpen(tx.id)}
                >
                  {tx.code}
                </button>
                <small>
                  Step {tx.step} · Giờ {(tx.step - 1) % 24}:00
                </small>
              </td>
              <td>
                <TypeLabel type={tx.type} />
              </td>
              <td className="mono account">{tx.nameOrig}</td>
              <td className="right amount-cell">{amount(tx.amount)}</td>
              <td>
                {tx.prediction ? (
                  <RiskBar score={tx.prediction.hybrid_score} />
                ) : (
                  <span className="muted">Chưa phân tích</span>
                )}
              </td>
              <td>
                {tx.prediction ? (
                  <Badge value={tx.prediction.risk_level} />
                ) : (
                  <Badge kind="analysis" value={tx.status} />
                )}
              </td>
              <td>
                <button
                  className="row-arrow"
                  onClick={() => onOpen(tx.id)}
                  aria-label={"Xem " + tx.code}
                >
                  <ArrowUpRight size={17} />
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
