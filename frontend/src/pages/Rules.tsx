import CreateRule from "./CreateRule";
import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import {
  Clock3,
  History,
  Info,
  Loader2,
  Pencil,
  Plus,
  ShieldCheck,
  SlidersHorizontal,
} from "lucide-react";
import { api, useAuth, useData, errorText } from "../api";
import type { Rule } from "../types";
import {
  Card,
  date,
  fmt,
  Modal,
  PageHeading,
  QueryState,
  useToast,
} from "../components";

export default function Rules() {
  const query = useData<Rule[]>("/rules");
  const { user } = useAuth(),
    toast = useToast(),
    client = useQueryClient();
  const [editing, setEditing] = useState<Rule | null>(null),
    [history, setHistory] = useState<Rule | null>(null),
    [threshold, setThreshold] = useState(""),
    [weight, setWeight] = useState(""),
    [busy, setBusy] = useState(false);
  const versions = useData<any[]>(
    "/rules/" + history?.id + "/history",
    {},
    !!history,
  );
  async function save(rule: Rule, enabled = rule.enabled) {
    setBusy(true);
    try {
      await api.patch("/rules/" + rule.id, {
        enabled,
        threshold: Number(editing ? threshold : rule.threshold),
        weight: Number(editing ? weight : rule.weight),
      });
      client.invalidateQueries();
      setEditing(null);
      toast(
        "Đã lưu phiên bản luật mới. Chỉ áp dụng cho giao dịch phân tích tiếp theo.",
      );
    } catch (e) {
      toast(errorText(e), true);
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <PageHeading
        eyebrow="RULE-BASED DETECTION"
        title="Luật nghiệp vụ"
        description="Cấu hình các tín hiệu rủi ro minh bạch, có phiên bản và khả năng truy vết."
        actions={<CreateRule />}
      />
      <div className="rules-summary">
        <div>
          <span className="kpi-icon blue">
            <SlidersHorizontal size={20} />
          </span>
          <div>
            <strong>{query.data?.length ?? "—"}</strong>
            <span>Luật trong hệ thống</span>
          </div>
        </div>
        <div>
          <span className="kpi-icon green">
            <ShieldCheck size={20} />
          </span>
          <div>
            <strong>
              {query.data?.filter((r) => r.enabled).length ?? "—"}
            </strong>
            <span>Luật đang bật</span>
          </div>
        </div>
        <div>
          <span className="kpi-icon amber">
            <Clock3 size={20} />
          </span>
          <div>
            <strong>24 step</strong>
            <span>Cửa sổ dữ liệu lịch sử</span>
          </div>
        </div>
      </div>
      <QueryState query={query}>
        <div className="rules-grid">
          {query.data?.map((rule) => (
            <Card
              key={rule.id}
              className={"rule-card " + (!rule.enabled ? "rule-disabled" : "")}
            >
              <div className="rule-top">
                <span className="rule-code">{rule.code}</span>
                <span className="rule-version">v{rule.version}</span>
                <button
                  className={"switch " + (rule.enabled ? "on" : "")}
                  role="switch"
                  aria-checked={rule.enabled}
                  aria-label={"Bật hoặc tắt " + rule.name}
                  disabled={user?.role !== "admin" || busy}
                  onClick={() => save(rule, !rule.enabled)}
                >
                  <span />
                </button>
              </div>
              <h2>{rule.name}</h2>
              <p>{rule.description}</p>
              <div className="rule-config">
                <div>
                  <span>Giá trị ngưỡng</span>
                  <strong>{fmt(rule.threshold, 2)}</strong>
                </div>
                <div>
                  <span>Trọng số</span>
                  <strong>
                    {rule.weight}
                    <small>/100</small>
                  </strong>
                </div>
                <div>
                  <span>Lần kích hoạt</span>
                  <strong>{fmt(rule.trigger_count)}</strong>
                </div>
              </div>
              <div className="rule-actions">
                <button className="text-btn" onClick={() => setHistory(rule)}>
                  <History size={14} />
                  Lịch sử phiên bản
                </button>
                <button
                  className="text-link"
                  disabled={user?.role !== "admin"}
                  onClick={() => {
                    setEditing(rule);
                    setThreshold(String(rule.threshold));
                    setWeight(String(rule.weight));
                  }}
                >
                  <Pencil size={14} />
                  Chỉnh sửa
                </button>
              </div>
            </Card>
          ))}
        </div>
      </QueryState>
      <div className="info-box">
        <Info size={19} />
        <div>
          <strong>Phân biệt cấu hình nghiệp vụ và kết quả thực nghiệm</strong>
          <p>
            Ngưỡng gốc R001/R006 lấy từ phân bố tập train. Các luật lịch sử cần
            ít nhất ba giao dịch ở step trước; thiếu dữ liệu sẽ không kích hoạt.
            Khi chỉnh cấu hình, cần kiểm định lại hiệu quả cảnh báo. Kết quả
            nghiên cứu vẫn gắn với cấu hình ban đầu.
          </p>
        </div>
      </div>
      {editing && (
        <Modal
          title={"Chỉnh sửa luật " + editing.code}
          onClose={() => setEditing(null)}
        >
          <h3>{editing.name}</h3>
          <p className="muted">{editing.description}</p>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              save(editing);
            }}
          >
            <div className="form-grid">
              <label>
                Giá trị ngưỡng
                <input
                  type="number"
                  min="0"
                  max="1000000000000000"
                  step="any"
                  required
                  value={threshold}
                  onChange={(e) => setThreshold(e.target.value)}
                />
              </label>
              <label>
                Trọng số (0–100)
                <input
                  type="number"
                  min="0"
                  max="100"
                  step="1"
                  required
                  value={weight}
                  onChange={(e) => setWeight(e.target.value)}
                />
              </label>
            </div>
            <p className="info-inline">
              <History size={15} />
              Lưu sẽ tạo phiên bản {editing.version + 1}, giữ lịch sử cấu hình
              cũ.
            </p>
            <div className="modal-actions">
              <button
                type="button"
                className="btn"
                onClick={() => setEditing(null)}
              >
                Hủy
              </button>
              <button className="btn primary" disabled={busy}>
                {busy && <Loader2 size={15} className="spin" />}Lưu phiên bản
                mới
              </button>
            </div>
          </form>
        </Modal>
      )}
      {history && (
        <Modal
          title={"Lịch sử " + history.code}
          onClose={() => setHistory(null)}
        >
          <QueryState query={versions}>
            {versions.data?.map((v) => (
              <div className="version-history" key={v.id}>
                <span className="rule-code">v{v.version}</span>
                <div>
                  <strong>
                    Ngưỡng {fmt(v.config.threshold, 2)} · Trọng số{" "}
                    {v.config.weight}
                  </strong>
                  <p>
                    {v.config.enabled ? "Đang bật" : "Đã tắt"} ·{" "}
                    {date(v.created_at)}
                  </p>
                </div>
              </div>
            ))}
          </QueryState>
        </Modal>
      )}
    </>
  );
}
