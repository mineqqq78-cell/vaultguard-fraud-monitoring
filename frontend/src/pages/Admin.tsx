import { useEffect, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  Check,
  CheckCircle2,
  Database,
  History,
  Info,
  KeyRound,
  Loader2,
  Monitor,
  Moon,
  Pencil,
  Plus,
  Save,
  Search,
  ShieldCheck,
  Sun,
  UserRound,
  UsersRound,
} from "lucide-react";
import { api, errorText, useAuth, useData } from "../api";
import type { Page, User } from "../types";
import {
  Card,
  date,
  Empty,
  fmt,
  Modal,
  PageHeading,
  Pagination,
  QueryState,
  SearchBox,
  useToast,
} from "../components";

export function Users() {
  const [q, setQ] = useState(""),
    [editing, setEditing] = useState<User | null>(null),
    [creating, setCreating] = useState(false),
    [busy, setBusy] = useState(false);
  const query = useData<User[]>("/users", { q }),
    client = useQueryClient(),
    toast = useToast();
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const data = new FormData(e.currentTarget),
      payload: Record<string, unknown> = {
        name: data.get("name"),
        role: data.get("role"),
      };
    if (editing) {
      payload.active = data.get("active") === "on";
      if (data.get("password")) payload.password = data.get("password");
    } else {
      payload.email = data.get("email");
      payload.password = data.get("password");
    }
    setBusy(true);
    try {
      if (editing) await api.patch("/users/" + editing.id, payload);
      else await api.post("/users", payload);
      client.invalidateQueries({ queryKey: ["/users"] });
      setEditing(null);
      setCreating(false);
      toast(
        editing
          ? "Đã cập nhật tài khoản và thu hồi phiên cũ."
          : "Đã tạo tài khoản.",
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
        eyebrow="QUẢN TRỊ & PHÂN QUYỀN"
        title="Người dùng"
        description="Quản lý quyền truy cập và tài khoản nhân viên trong hệ thống."
        actions={
          <button className="btn primary" onClick={() => setCreating(true)}>
            <Plus size={16} />
            Thêm người dùng
          </button>
        }
      />
      <Card>
        <div className="table-toolbar">
          <SearchBox
            value={q}
            onChange={setQ}
            placeholder="Tìm tên hoặc email người dùng…"
          />
          <span className="muted">{fmt(query.data?.length)} tài khoản</span>
        </div>
        <QueryState query={query}>
          {query.data?.length ? (
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Người dùng</th>
                    <th>Email</th>
                    <th>Vai trò</th>
                    <th>Trạng thái</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {query.data.map((u) => (
                    <tr key={u.id}>
                      <td>
                        <span className="owner-label">
                          <span className="avatar">{u.name[0]}</span>
                          <strong>{u.name}</strong>
                        </span>
                      </td>
                      <td className="muted">{u.email}</td>
                      <td>
                        <span className={"role-pill " + u.role}>
                          {u.role === "admin" ? (
                            <ShieldCheck size={13} />
                          ) : (
                            <UserRound size={13} />
                          )}{" "}
                          {u.role === "admin"
                            ? "Quản trị viên"
                            : "Chuyên viên phân tích"}
                        </span>
                      </td>
                      <td>
                        <span
                          className={"badge " + (u.active ? "thap" : "da_dong")}
                        >
                          <i />
                          {u.active ? "Đang hoạt động" : "Đã khóa"}
                        </span>
                      </td>
                      <td>
                        <button
                          className="btn small"
                          onClick={() => setEditing(u)}
                        >
                          <Pencil size={13} />
                          Chỉnh sửa
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <Empty title="Không tìm thấy người dùng" />
          )}
        </QueryState>
      </Card>
      <div className="permission-grid">
        <Card title="Quản trị viên">
          <ul>
            <li>Quản lý tài khoản và phân quyền</li>
            <li>Cấu hình luật và mô hình</li>
            <li>Xem nhật ký và cài đặt hệ thống</li>
            <li>Toàn bộ nghiệp vụ giám sát và điều tra</li>
          </ul>
        </Card>
        <Card title="Chuyên viên phân tích">
          <ul>
            <li>Tra cứu, nhập và phân tích giao dịch</li>
            <li>Xác minh cảnh báo và ghi chú điều tra</li>
            <li>Xem thống kê và báo cáo đánh giá</li>
            <li>Xuất dữ liệu theo quyền truy cập</li>
          </ul>
        </Card>
      </div>
      {(creating || editing) && (
        <Modal
          title={editing ? "Chỉnh sửa người dùng" : "Thêm người dùng"}
          onClose={() => {
            setEditing(null);
            setCreating(false);
          }}
        >
          <form onSubmit={submit} className="stack-form">
            <label>
              Họ và tên
              <input
                name="name"
                minLength={2}
                maxLength={120}
                defaultValue={editing?.name}
                required
              />
            </label>
            {!editing && (
              <label>
                Email
                <input type="email" name="email" required maxLength={180} />
              </label>
            )}
            <label>
              Vai trò
              <select name="role" defaultValue={editing?.role || "analyst"}>
                <option value="analyst">Chuyên viên phân tích</option>
                <option value="admin">Quản trị viên</option>
              </select>
            </label>
            <label>
              {editing ? "Mật khẩu mới (để trống nếu giữ nguyên)" : "Mật khẩu"}
              <input
                autoComplete="new-password"
                type="password"
                name="password"
                minLength={12}
                maxLength={128}
                required={!editing}
              />
              <small>Tối thiểu 12 ký tự. Mật khẩu được băm bằng Argon2.</small>
            </label>
            {editing && (
              <label className="checkbox-label">
                <input
                  type="checkbox"
                  name="active"
                  defaultChecked={editing.active}
                />
                Cho phép đăng nhập
              </label>
            )}
            <div className="info-box">
              <KeyRound size={17} />
              <p>
                Đổi quyền, khóa tài khoản hoặc đặt lại mật khẩu sẽ thu hồi các
                phiên đăng nhập hiện tại của người dùng đó.
              </p>
            </div>
            <div className="modal-actions">
              <button
                type="button"
                className="btn"
                onClick={() => {
                  setEditing(null);
                  setCreating(false);
                }}
              >
                Hủy
              </button>
              <button className="btn primary" disabled={busy}>
                {busy ? (
                  <Loader2 size={15} className="spin" />
                ) : (
                  <Save size={15} />
                )}
                Lưu tài khoản
              </button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}

const ACTIONS: Record<string, string> = {
  tao_luat: "Tạo luật",
  dang_nhap: "Đăng nhập",
  dang_xuat: "Đăng xuất",
  dang_nhap_that_bai: "Đăng nhập thất bại",
  phan_tich_giao_dich: "Phân tích giao dịch",
  nhap_csv: "Nhập giao dịch",
  thay_doi_luat: "Thay đổi luật",
  xu_ly_canh_bao: "Xử lý cảnh báo",
  ghi_chu_dieu_tra: "Ghi chú điều tra",
  chuyen_mo_hinh: "Chuyển mô hình",
  tao_tai_khoan: "Tạo tài khoản",
  cap_nhat_tai_khoan: "Cập nhật tài khoản",
  thay_doi_cau_hinh: "Thay đổi cài đặt",
  xuat_csv: "Xuất giao dịch",
  xuat_canh_bao: "Xuất cảnh báo",
  tai_bao_cao: "Tải báo cáo",
};
export function Audit() {
  const [q, setQ] = useState(""),
    [page, setPage] = useState(1);
  const query = useData<
    Page<{
      id: number;
      user_name: string;
      action: string;
      detail: string;
      created_at: string;
    }>
  >("/audit", { q, page, page_size: 20 });
  return (
    <>
      <PageHeading
        eyebrow="THEO DÕI & TRUY VẾT"
        title="Nhật ký hoạt động"
        description="Theo dõi các thao tác quản trị và nghiệp vụ được ghi nhận tại backend."
      />
      <Card>
        <div className="table-toolbar">
          <SearchBox
            value={q}
            onChange={(v) => {
              setQ(v);
              setPage(1);
            }}
            placeholder="Tìm hành động hoặc nội dung nhật ký…"
          />
          <span className="chart-tag">
            <History size={13} />
            Nhật ký từ hệ thống
          </span>
        </div>
        <QueryState query={query}>
          {query.data && (
            <>
              {query.data.items.length ? (
                <div className="table-scroll">
                  <table>
                    <thead>
                      <tr>
                        <th>Thời gian</th>
                        <th>Người thao tác</th>
                        <th>Hành động</th>
                        <th>Nội dung</th>
                      </tr>
                    </thead>
                    <tbody>
                      {query.data.items.map((log) => (
                        <tr key={log.id}>
                          <td className="nowrap muted">
                            {date(log.created_at)}
                          </td>
                          <td>
                            <span className="owner-label">
                              <span className="avatar tiny">
                                {log.user_name[0]}
                              </span>
                              {log.user_name}
                            </span>
                          </td>
                          <td>
                            <span className="audit-action">
                              {ACTIONS[log.action] || log.action}
                            </span>
                          </td>
                          <td className="audit-detail">{log.detail}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <Empty title="Chưa có nhật ký phù hợp" />
              )}
              <Pagination
                page={page}
                total={query.data.total}
                pageSize={20}
                onPage={setPage}
              />
            </>
          )}
        </QueryState>
      </Card>
    </>
  );
}

type SettingsData = {
  general: { organization: string; analyst_alerts: boolean };
  environment: string;
  database: string;
  version: string;
  model: string;
  session_minutes: number;
  max_upload_mb: number;
  source: string;
};
export function Settings({
  theme,
  onTheme,
}: {
  theme: string;
  onTheme: (theme: string) => void;
}) {
  const query = useData<SettingsData>("/settings"),
    health = useData<{ database: string; model_loaded: boolean }>("/health"),
    { user } = useAuth(),
    toast = useToast(),
    client = useQueryClient();
  const [organization, setOrganization] = useState(""),
    [alerts, setAlerts] = useState(true),
    [busy, setBusy] = useState(false);
  useEffect(() => {
    if (query.data) {
      setOrganization(query.data.general.organization);
      setAlerts(query.data.general.analyst_alerts);
    }
  }, [query.data]);
  async function save(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      await api.patch("/settings", { organization, analyst_alerts: alerts });
      client.invalidateQueries({ queryKey: ["/settings"] });
      toast("Đã lưu cài đặt hệ thống.");
    } catch (e) {
      toast(errorText(e), true);
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <PageHeading
        eyebrow="TÙY CHỌN & VẬN HÀNH"
        title="Cài đặt hệ thống"
        description="Thông tin môi trường, tùy chọn giao diện và cấu hình tổ chức."
      />
      <QueryState query={query}>
        {query.data && (
          <div className="settings-layout">
            <div className="settings-main">
              <Card
                title="Thông tin tổ chức"
                description="Thông tin chung cho môi trường giám sát local"
              >
                <form className="padded-form" onSubmit={save}>
                  <label>
                    Tên tổ chức
                    <input
                      value={organization}
                      minLength={1}
                      maxLength={120}
                      onChange={(e) => setOrganization(e.target.value)}
                      required
                      disabled={user?.role !== "admin"}
                    />
                  </label>
                  <div className="setting-toggle">
                    <div>
                      <strong>Thông báo cho chuyên viên</strong>
                      <p>
                        Hiển thị số cảnh báo chưa xử lý trên thanh điều hướng
                      </p>
                    </div>
                    <button
                      type="button"
                      role="switch"
                      aria-checked={alerts}
                      className={"switch " + (alerts ? "on" : "")}
                      aria-label="Thông báo cho chuyên viên"
                      disabled={user?.role !== "admin"}
                      onClick={() => setAlerts((v) => !v)}
                    >
                      <span />
                    </button>
                  </div>
                  <button
                    className="btn primary"
                    disabled={busy || user?.role !== "admin"}
                  >
                    {busy ? (
                      <Loader2 size={15} className="spin" />
                    ) : (
                      <Save size={15} />
                    )}
                    Lưu thay đổi
                  </button>
                </form>
              </Card>
              <Card
                title="Giao diện"
                description="Tùy chọn chỉ áp dụng cho trình duyệt của bạn"
              >
                <div className="theme-options">
                  {[
                    { value: "light", label: "Giao diện sáng", icon: Sun },
                    { value: "dark", label: "Giao diện tối", icon: Moon },
                  ].map((t) => (
                    <button
                      className={theme === t.value ? "chosen" : ""}
                      key={t.value}
                      onClick={() => onTheme(t.value)}
                    >
                      <span className={"theme-preview " + t.value}>
                        <i />
                        <i />
                        <i />
                      </span>
                      <span>
                        <t.icon size={16} />
                        {t.label}
                        {theme === t.value && <CheckCircle2 size={16} />}
                      </span>
                    </button>
                  ))}
                </div>
              </Card>
              <Card
                title="Ngưỡng & phạm vi cảnh báo"
                description="Phân biệt ngưỡng kiểm định và tùy chỉnh vận hành"
              >
                <div className="padded">
                  <p>
                    Ngưỡng cảnh báo và trọng số hybrid được chọn trên
                    validation, lưu cùng phiên bản mô hình. Màn hình này không
                    ghi đè tùy ý kết quả nghiên cứu.
                  </p>
                  <p className="muted">
                    Điều chỉnh ngưỡng số tiền/trọng số luật trong mục Luật
                    nghiệp vụ. Sau điều chỉnh, cần kiểm định lại hiệu quả; kết
                    quả phân tích cũ vẫn giữ nguyên.
                  </p>
                  <p className="info-inline">
                    <Info size={15} />
                    Hệ thống không tự động chặn hoặc thực hiện giao dịch tiền
                    thật.
                  </p>
                </div>
              </Card>
            </div>
            <div>
              <Card title="Trạng thái hệ thống">
                <div className="system-status">
                  <div>
                    <span>
                      <Database size={17} />
                      Cơ sở dữ liệu
                    </span>
                    <span
                      className={
                        "status-light " +
                        (health.data?.database === "ok" ? "ok" : "")
                      }
                    >
                      <i />
                      {health.data?.database === "ok"
                        ? "Đã kết nối"
                        : "Kiểm tra kết nối"}
                    </span>
                  </div>
                  <div>
                    <span>
                      <ShieldCheck size={17} />
                      Mô hình ML
                    </span>
                    <span
                      className={
                        "status-light " +
                        (health.data?.model_loaded ? "ok" : "")
                      }
                    >
                      <i />
                      {health.data?.model_loaded ? "Sẵn sàng" : "Chưa nạp"}
                    </span>
                  </div>
                </div>
                <dl className="system-details">
                  <div>
                    <dt>Phiên bản ứng dụng</dt>
                    <dd>{query.data.version}</dd>
                  </div>
                  <div>
                    <dt>Môi trường</dt>
                    <dd>
                      {query.data.environment === "development"
                        ? "Phát triển local"
                        : "Triển khai"}
                    </dd>
                  </div>
                  <div>
                    <dt>Hệ quản trị CSDL</dt>
                    <dd>
                      {query.data.database === "sqlite"
                        ? "SQLite · kiểm thử local"
                        : "MySQL 8"}
                    </dd>
                  </div>
                  <div>
                    <dt>Mô hình hiện tại</dt>
                    <dd>{query.data.model || "Chưa có"}</dd>
                  </div>
                  <div>
                    <dt>Thời hạn phiên</dt>
                    <dd>{query.data.session_minutes} phút</dd>
                  </div>
                  <div>
                    <dt>Giới hạn tệp nhập</dt>
                    <dd>{query.data.max_upload_mb} MB</dd>
                  </div>
                </dl>
              </Card>
              <div className="source-note">
                <div>
                  <Database size={21} />
                  <h3>Nguồn dữ liệu</h3>
                </div>
                <strong>PaySim</strong>
                <p>
                  Dataset chính thức trên Kaggle. Dữ liệu tài chính được mô
                  phỏng cho mục đích nghiên cứu.
                </p>
                <span>ealaxi/paysim1</span>
              </div>
            </div>
          </div>
        )}
      </QueryState>
    </>
  );
}
