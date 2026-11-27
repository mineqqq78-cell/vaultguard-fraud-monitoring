import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import {
  ArrowDownToLine,
  ArrowUpRight,
  CheckCircle2,
  Clock3,
  FileText,
  Info,
  Loader2,
  MessageSquare,
  Send,
  ShieldAlert,
  Sparkles,
  UserRound,
} from "lucide-react";
import { api, useData, download, errorText } from "../api";
import { useChat } from "../ChatWidget";
import type { Alert, Dashboard, Page } from "../types";
import {
  Badge,
  Card,
  CONCLUSIONS,
  date,
  Empty,
  fmt,
  LEVELS,
  Modal,
  PageHeading,
  Pagination,
  QueryState,
  RiskBar,
  STATUSES,
  TypeLabel,
  useToast,
} from "../components";
import { PredictionResult } from "./Transactions";

function AlertDrawer({ id, onClose }: { id: number; onClose: () => void }) {
  const query = useData<Alert>("/alerts/" + id),
    team = useData<{ id: number; name: string }[]>("/team");
  const a = query.data;
  const [status, setStatus] = useState("moi"),
    [owner, setOwner] = useState(""),
    [conclusion, setConclusion] = useState("chua_xac_dinh"),
    [note, setNote] = useState(""),
    [busy, setBusy] = useState(false);
  const toast = useToast(),
    client = useQueryClient(),
    { openWithContext } = useChat();
  useEffect(() => {
    if (a) {
      setStatus(a.status);
      setOwner(a.owner_id ? String(a.owner_id) : "");
      setConclusion(a.conclusion);
    }
  }, [a]);
  async function save() {
    setBusy(true);
    try {
      await api.patch("/alerts/" + id, {
        status,
        owner_id: owner ? Number(owner) : null,
        conclusion,
      });
      client.invalidateQueries();
      toast("Đã cập nhật hồ sơ cảnh báo.");
    } catch (e) {
      toast(errorText(e), true);
    } finally {
      setBusy(false);
    }
  }
  async function addNote() {
    if (!note.trim()) return;
    setBusy(true);
    try {
      await api.post(`/alerts/${id}/notes`, { content: note });
      setNote("");
      client.invalidateQueries({ queryKey: ["/alerts/" + id] });
      toast("Đã lưu ghi chú điều tra.");
    } catch (e) {
      toast(errorText(e), true);
    } finally {
      setBusy(false);
    }
  }
  return (
    <Modal title={"Hồ sơ cảnh báo #" + id} onClose={onClose} drawer>
      <QueryState query={query}>
        {a && (
          <>
            <div className="alert-overline">
              <span className="mono">{a.transaction.code}</span>
              <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                <button
                  type="button"
                  className="btn small"
                  onClick={() =>
                    openWithContext(
                      {
                        alertId: a.id,
                        transactionId: a.transaction.id,
                        label: `Cảnh báo #${a.id} · ${a.transaction.code}`,
                      },
                      `Phân tích cảnh báo #${a.id} (${a.transaction.code}) và đề xuất hành động xử lý.`,
                    )
                  }
                >
                  <Sparkles size={14} />
                  Hỏi AI
                </button>
                <Badge kind="status" value={a.status} />
              </div>
            </div>
            <div className="detail-meta">
              <span>
                Giao dịch <TypeLabel type={a.transaction.type} />
              </span>
              <span>
                Giá trị <strong>{fmt(a.transaction.amount, 2)} PaySim</strong>
              </span>
              <span>
                Tài khoản gửi{" "}
                <strong className="mono">{a.transaction.nameOrig}</strong>
              </span>
              <span>
                Tài khoản nhận{" "}
                <strong className="mono">{a.transaction.nameDest}</strong>
              </span>
            </div>
            {a.transaction.prediction && (
              <PredictionResult prediction={a.transaction.prediction} />
            )}
            <div className="detail-section">
              <h3>Xử lý & phân công</h3>
              <div className="form-grid">
                <label>
                  Trạng thái
                  <select
                    value={status}
                    onChange={(e) => setStatus(e.target.value)}
                  >
                    {Object.entries(STATUSES).map(([k, v]) => (
                      <option key={k} value={k}>
                        {v}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Người phụ trách
                  <select
                    value={owner}
                    onChange={(e) => setOwner(e.target.value)}
                  >
                    <option value="">Chưa phân công</option>
                    {team.data?.map((u) => (
                      <option key={u.id} value={u.id}>
                        {u.name}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="span-two">
                  Kết luận điều tra
                  <select
                    value={conclusion}
                    onChange={(e) => setConclusion(e.target.value)}
                  >
                    {Object.entries(CONCLUSIONS).map(([k, v]) => (
                      <option key={k} value={k}>
                        {v}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
              <button
                className="btn primary full"
                disabled={busy}
                onClick={save}
              >
                {busy ? (
                  <Loader2 size={15} className="spin" />
                ) : (
                  <CheckCircle2 size={15} />
                )}
                Lưu cập nhật
              </button>
            </div>
            <div className="detail-section">
              <h3>
                Ghi chú điều tra <MessageSquare size={16} />
              </h3>
              {a.notes?.map((n) => (
                <div className="investigation-note" key={n.id}>
                  <div>
                    <strong>{n.author}</strong>
                    <time>{date(n.created_at)}</time>
                  </div>
                  <p>{n.content}</p>
                </div>
              ))}
              <label className="sr-only" htmlFor="investigation-note">
                Nội dung ghi chú
              </label>
              <textarea
                id="investigation-note"
                maxLength={5000}
                rows={3}
                placeholder="Ghi lại nhận định và thông tin xác minh…"
                value={note}
                onChange={(e) => setNote(e.target.value)}
              />
              <button
                className="btn small"
                disabled={busy || !note.trim()}
                onClick={addNote}
              >
                <Send size={14} />
                Thêm ghi chú
              </button>
            </div>
            <div className="detail-section">
              <h3>Lịch sử xử lý</h3>
              <div className="timeline-item">
                <span />
                <div>
                  <strong>Cảnh báo được tạo</strong>
                  <small>{date(a.created_at)}</small>
                </div>
              </div>
              {a.history?.map((h) => {
                let state = "";
                try {
                  state = STATUSES[JSON.parse(h.event).after.status] || "";
                } catch {}
                return (
                  <div className="timeline-item" key={h.id}>
                    <span />
                    <div>
                      <strong>{h.author} cập nhật hồ sơ</strong>
                      <p>{state}</p>
                      <small>{date(h.created_at)}</small>
                    </div>
                  </div>
                );
              })}
            </div>
          </>
        )}
      </QueryState>
    </Modal>
  );
}

export default function Alerts() {
  const [params, setParams] = useSearchParams();
  const [open, setOpen] = useState<number | null>(
      params.get("open") ? Number(params.get("open")) : null,
    ),
    [status, setStatus] = useState(""),
    [risk, setRisk] = useState(""),
    [page, setPage] = useState(1),
    [type, setType] = useState("");
  const query = useData<Page<Alert>>("/alerts", {
      page,
      page_size: 15,
      status: status || undefined,
      risk_level: risk || undefined,
      type: type || undefined,
    }),
    stats = useData<Dashboard>("/dashboard");
  const toast = useToast();
  useEffect(() => {
    if (params.get("open")) setOpen(Number(params.get("open")));
  }, [params]);
  async function exportData() {
    try {
      await download("/alerts/export", "vaultguard-canh-bao.csv", {
        status: status || undefined,
        risk_level: risk || undefined,
        type: type || undefined,
      });
      toast("Đã tải báo cáo cảnh báo.");
    } catch (e) {
      toast(errorText(e), true);
    }
  }
  return (
    <>
      <PageHeading
        eyebrow="ĐIỀU TRA & PHẢN HỒI"
        title="Trung tâm cảnh báo"
        description="Tập trung tín hiệu rủi ro, ưu tiên xác minh và theo dõi từng hồ sơ."
        actions={
          <button className="btn" onClick={exportData}>
            <ArrowDownToLine size={16} />
            Xuất báo cáo
          </button>
        }
      />
      <div className="kpi-grid alert-kpis">
        {[
          {
            title: "Tổng cảnh báo",
            value: stats.data?.flagged,
            icon: ShieldAlert,
            color: "amber",
          },
          {
            title: "Chưa xử lý",
            value: stats.data?.open_alerts,
            icon: Clock3,
            color: "red",
          },
          {
            title: "Đang xem xét",
            value:
              stats.data?.alert_statuses.find((s) => s.name === "dang_xem_xet")
                ?.value || 0,
            icon: FileText,
            color: "blue",
          },
          {
            title: "Đã xử lý / Đã đóng",
            value:
              stats.data?.alert_statuses
                .filter((s) => ["da_xu_ly", "da_dong"].includes(s.name))
                .reduce((a, b) => a + b.value, 0) || 0,
            icon: CheckCircle2,
            color: "green",
          },
        ].map((k) => (
          <div className="kpi-card compact" key={k.title}>
            <span className={"kpi-icon " + k.color}>
              <k.icon size={20} />
            </span>
            <div>
              <span>{k.title}</span>
              <strong>{stats.isPending ? "—" : fmt(k.value)}</strong>
            </div>
          </div>
        ))}
      </div>
      <Card>
        <div className="alert-tabs">
          <div>
            <button
              className={!status ? "selected" : ""}
              onClick={() => {
                setStatus("");
                setPage(1);
              }}
            >
              Tất cả cảnh báo <span>{stats.data?.flagged ?? "—"}</span>
            </button>
            {["moi", "dang_xem_xet", "da_xu_ly"].map((s) => (
              <button
                key={s}
                className={status === s ? "selected" : ""}
                onClick={() => {
                  setStatus(s);
                  setPage(1);
                }}
              >
                {STATUSES[s]}
              </button>
            ))}
          </div>
          <select
            value={risk}
            aria-label="Mức rủi ro cảnh báo"
            onChange={(e) => {
              setRisk(e.target.value);
              setPage(1);
            }}
          >
            <option value="">Mọi mức rủi ro</option>
            {Object.entries(LEVELS).map(([k, v]) => (
              <option value={k} key={k}>
                {v}
              </option>
            ))}
          </select>
          <select
            aria-label="Trạng thái cảnh báo"
            value={status}
            onChange={(e) => {
              setStatus(e.target.value);
              setPage(1);
            }}
          >
            <option value="">Mọi trạng thái</option>
            {Object.entries(STATUSES).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </select>
          <select
            aria-label="Loại giao dịch cảnh báo"
            value={type}
            onChange={(e) => {
              setType(e.target.value);
              setPage(1);
            }}
          >
            <option value="">Mọi loại giao dịch</option>
            {Object.entries(TYPES_LOCAL).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </select>
        </div>
        <QueryState query={query}>
          {query.data && (
            <>
              {query.data.items.length ? (
                <div className="table-scroll">
                  <table>
                    <thead>
                      <tr>
                        <th>Cảnh báo</th>
                        <th>Giao dịch</th>
                        <th>Điểm rủi ro</th>
                        <th>Trạng thái</th>
                        <th>Người phụ trách</th>
                        <th>Tạo lúc</th>
                        <th />
                      </tr>
                    </thead>
                    <tbody>
                      {query.data.items.map((a) => (
                        <tr key={a.id}>
                          <td>
                            <button
                              className="table-link"
                              onClick={() => setOpen(a.id)}
                            >
                              Cảnh báo #{a.id}
                            </button>
                            <small>
                              {a.transaction.prediction && (
                                <Badge
                                  value={a.transaction.prediction.risk_level}
                                />
                              )}
                            </small>
                          </td>
                          <td>
                            <span className="mono">{a.transaction.code}</span>
                            <small>{TYPES_LOCAL[a.transaction.type]}</small>
                          </td>
                          <td>
                            <RiskBar
                              score={
                                a.transaction.prediction?.hybrid_score || 0
                              }
                            />
                          </td>
                          <td>
                            <Badge kind="status" value={a.status} />
                          </td>
                          <td>
                            <span className="owner-label">
                              <span
                                className={
                                  "avatar tiny " +
                                  (!a.owner_name ? "unassigned" : "")
                                }
                              >
                                {a.owner_name ? (
                                  a.owner_name[0]
                                ) : (
                                  <UserRound size={12} />
                                )}
                              </span>
                              {a.owner_name || "Chưa phân công"}
                            </span>
                          </td>
                          <td className="muted nowrap">{date(a.created_at)}</td>
                          <td>
                            <button
                              className="row-arrow"
                              aria-label={"Mở cảnh báo " + a.id}
                              onClick={() => setOpen(a.id)}
                            >
                              <ArrowUpRight size={17} />
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <Empty
                  title="Không có cảnh báo phù hợp"
                  description="Điều chỉnh bộ lọc hoặc phân tích thêm giao dịch."
                />
              )}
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
        Trạng thái xử lý và kết luận điều tra được lưu riêng. Không suy diễn
        nhãn gian lận từ điểm rủi ro.
      </p>
      {open !== null && (
        <AlertDrawer
          id={open}
          onClose={() => {
            setOpen(null);
            setParams({});
          }}
        />
      )}
    </>
  );
}
const TYPES_LOCAL: Record<string, string> = {
  TRANSFER: "Chuyển tiền",
  CASH_OUT: "Rút tiền",
  PAYMENT: "Thanh toán",
  CASH_IN: "Nạp tiền",
  DEBIT: "Ghi nợ",
};
