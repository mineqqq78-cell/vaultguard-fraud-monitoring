import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import {
  Navigate,
  NavLink,
  Route,
  Routes,
  useLocation,
  useNavigate,
} from "react-router-dom";
import {
  Activity,
  ArrowRight,
  ArrowUpRight,
  Bell,
  BrainCircuit,
  ChartNoAxesCombined,
  ChevronDown,
  ChevronRight,
  ChevronsLeft,
  Database,
  Eye,
  EyeOff,
  FileClock,
  FlaskConical,
  LayoutDashboard,
  LifeBuoy,
  Loader2,
  LockKeyhole,
  LogOut,
  Menu,
  Moon,
  ScanLine,
  Search,
  Settings as SettingsIcon,
  ShieldAlert,
  ShieldCheck,
  SlidersHorizontal,
  Sun,
  UsersRound,
  WalletCards,
  X,
} from "lucide-react";
import { motion, useReducedMotion } from "framer-motion";
import { AuthProvider, errorText, useAuth, useData } from "./api";
import { ChatProvider } from "./ChatWidget";
import { Logo, ToastProvider, useToast } from "./components";
import type { Dashboard as DashboardData } from "./types";
import Dashboard from "./pages/Dashboard";
import Transactions from "./pages/Transactions";
import Detection from "./pages/Detection";
import Alerts from "./pages/Alerts";
import ModelEvaluation, { ModelManagement } from "./pages/Models";
import Rules from "./pages/Rules";
import { Users, Audit, Settings } from "./pages/Admin";

const navigation = [
  {
    section: "GIÁM SÁT",
    items: [
      { path: "/", title: "Tổng quan", icon: LayoutDashboard },
      { path: "/transactions", title: "Quản lý giao dịch", icon: WalletCards },
      { path: "/detection", title: "Phát hiện gian lận", icon: ScanLine },
      { path: "/alerts", title: "Trung tâm cảnh báo", icon: ShieldAlert },
    ],
  },
  {
    section: "PHÂN TÍCH & MÔ HÌNH",
    items: [
      {
        path: "/analytics",
        title: "Phân tích thống kê",
        icon: ChartNoAxesCombined,
      },
      { path: "/evaluation", title: "Đánh giá mô hình", icon: FlaskConical },
      { path: "/rules", title: "Luật nghiệp vụ", icon: SlidersHorizontal },
      {
        path: "/models",
        title: "Quản lý mô hình",
        icon: BrainCircuit,
        admin: true,
      },
    ],
  },
  {
    section: "QUẢN TRỊ",
    items: [
      { path: "/users", title: "Người dùng", icon: UsersRound, admin: true },
      {
        path: "/audit",
        title: "Nhật ký hoạt động",
        icon: FileClock,
        admin: true,
      },
    ],
  },
];
function Login() {
  const { login } = useAuth(),
    toast = useToast();
  const [email, setEmail] = useState("admin@vaultguard.local"),
    [password, setPassword] = useState(""),
    [visible, setVisible] = useState(false),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await login(email, password);
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="login-page">
      <div className="login-story">
        <Logo />
        <div className="login-pitch">
          <span className="login-eyebrow">
            <span className="live-dot" />
            NỀN TẢNG GIÁM SÁT TÀI CHÍNH THÔNG MINH
          </span>
          <h1>
            Mỗi giao dịch.
            <br />
            Một lớp <span>bảo vệ.</span>
          </h1>
          <p>
            Biến dữ liệu thành tín hiệu. Kết hợp học máy và luật nghiệp vụ để
            chủ động nhận diện rủi ro.
          </p>
          <div className="login-visual">
            <div className="visual-grid" />
            <div className="visual-orbit orbit-1" />
            <div className="visual-orbit orbit-2" />
            <div className="visual-orbit orbit-3" />
            <div className="visual-shield">
              <ShieldCheck size={72} strokeWidth={1.3} />
            </div>
            <div className="visual-tag tag-a">
              <BrainCircuit size={19} />
              <span>
                Học máy<strong>Nhận diện mẫu bất thường</strong>
              </span>
              <i />
            </div>
            <div className="visual-tag tag-b">
              <ShieldCheck size={19} />
              <span>
                Luật nghiệp vụ<strong>Minh bạch & truy vết</strong>
              </span>
              <i />
            </div>
            <div className="visual-tag tag-c">
              <Activity size={19} />
              <span>
                Giám sát rủi ro<strong>Phân tích từng giao dịch</strong>
              </span>
              <i />
            </div>
            <svg className="visual-line" viewBox="0 0 480 140">
              <path d="M0 105 L45 105 L60 90 L75 110 L100 70 L125 85 L150 20 L170 100 L195 60 L230 60 L250 75 L290 25 L320 55 L340 40 L370 55 L400 15 L435 35 L480 10" />
            </svg>
          </div>
        </div>
        <div className="login-story-footer">
          <span>
            <LockKeyhole size={14} />
            Bảo mật quyền truy cập
          </span>
          <span>Giải thích được bằng dữ liệu</span>
        </div>
      </div>
      <div className="login-form-panel">
        <div className="login-form-inner">
          <div className="login-symbol">
            <ShieldCheck size={28} />
          </div>
          <span className="eyebrow">CHÀO MỪNG TRỞ LẠI</span>
          <h2>Đăng nhập VaultGuard</h2>
          <p>Truy cập không gian giám sát giao dịch của bạn.</p>
          <form onSubmit={submit}>
            <label>
              Email
              <input
                type="email"
                autoComplete="username"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                placeholder="ten@tochuc.com"
              />
            </label>
            <label>
              Mật khẩu
              <div className="password-input">
                <input
                  type={visible ? "text" : "password"}
                  autoComplete="current-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  placeholder="Nhập mật khẩu của bạn"
                />
                <button
                  type="button"
                  aria-label={visible ? "Ẩn mật khẩu" : "Hiện mật khẩu"}
                  onClick={() => setVisible(!visible)}
                >
                  {visible ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
            </label>
            {error && (
              <div className="login-error" role="alert">
                <ShieldAlert size={17} />
                {error}
              </div>
            )}
            <button className="btn primary full large" disabled={busy}>
              {busy ? (
                <Loader2 className="spin" size={18} />
              ) : (
                <>
                  Đăng nhập
                  <ArrowRight size={18} />
                </>
              )}
            </button>
          </form>
          <div className="login-note">
            <LockKeyhole size={16} />
            <p>
              Tài khoản local được tạo khi thiết lập dự án.
              <br />
              Xem <code>.runtime/local-account.txt</code> trên máy của bạn.
            </p>
          </div>
          <div className="login-environment">
            <span className="live-dot" />
            Môi trường nghiên cứu local · Dữ liệu PaySim
          </div>
        </div>
        <span className="login-copyright">
          © 2026 VaultGuard · Nền tảng giám sát rủi ro
        </span>
      </div>
    </div>
  );
}

function Shell() {
  const { user, logout } = useAuth(),
    toast = useToast(),
    location = useLocation(),
    navigate = useNavigate(),
    reduce = useReducedMotion();
  const [collapsed, setCollapsed] = useState(false),
    [mobile, setMobile] = useState(false),
    [theme, setTheme] = useState(
      () => localStorage.getItem("vaultguard-theme") || "light",
    ),
    [search, setSearch] = useState("");
  const stats = useData<DashboardData>("/dashboard", {}, !!user),
    settings = useData<{
      general: { organization: string; analyst_alerts: boolean };
    }>("/settings", {}, !!user);
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("vaultguard-theme", theme);
  }, [theme]);
  useEffect(() => {
    setMobile(false);
  }, [location.pathname]);
  if (!user) return <Login />;
  const title =
    navigation.flatMap((n) => n.items).find((n) => n.path === location.pathname)
      ?.title || "Cài đặt";
  function Protected({ children }: { children: React.ReactNode }) {
    return user?.role === "admin" ? (
      children
    ) : (
      <div className="error-state">
        <LockKeyhole size={28} />
        <h2>Không có quyền truy cập</h2>
        <p>Trang này dành cho quản trị viên hệ thống.</p>
        <NavLink className="btn" to="/">
          Về tổng quan
        </NavLink>
      </div>
    );
  }
  return (
    <ChatProvider>
      <div className={"app-shell " + (collapsed ? "sidebar-collapsed" : "")}>
      {mobile && (
        <div className="mobile-overlay" onClick={() => setMobile(false)} />
      )}
      <aside className={"sidebar " + (mobile ? "mobile-open" : "")}>
        <NavLink to="/" className="brand-link">
          <Logo compact={collapsed} />
        </NavLink>
        <div className="workspace-select">
          <span className="workspace-icon">
            <ShieldCheck size={17} />
          </span>
          <div>
            <strong>
              {settings.data?.general.organization || "VaultGuard"}
            </strong>
            <small>Không gian giám sát</small>
          </div>
          <span className="workspace-chip">LOCAL</span>
        </div>
        <nav aria-label="Điều hướng chính">
          {navigation.map((group) => (
            <div className="nav-group" key={group.section}>
              <div className="nav-section-label">{group.section}</div>
              {group.items
                .filter(
                  (item) =>
                    !("admin" in item && item.admin) || user.role === "admin",
                )
                .map((item) => (
                  <NavLink
                    end={item.path === "/"}
                    key={item.path}
                    to={item.path}
                    title={collapsed ? item.title : undefined}
                    className={({ isActive }) =>
                      "nav-item " + (isActive ? "active" : "")
                    }
                  >
                    <item.icon size={18} />
                    <span>{item.title}</span>
                    {item.path === "/alerts" &&
                      settings.data?.general.analyst_alerts !== false &&
                      !!stats.data?.open_alerts && (
                        <span className="nav-badge">
                          {stats.data.open_alerts}
                        </span>
                      )}
                  </NavLink>
                ))}
            </div>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="sidebar-model">
            <div className="sidebar-model-icon">
              <BrainCircuit size={22} />
              <span />
            </div>
            <strong>Giám sát thông minh</strong>
            <p>Học máy kết hợp luật nghiệp vụ</p>
            <NavLink to="/evaluation">
              Khám phá mô hình <ArrowUpRight size={14} />
            </NavLink>
          </div>
          <NavLink
            to="/settings"
            className={({ isActive }) =>
              "nav-item " + (isActive ? "active" : "")
            }
            title={collapsed ? "Cài đặt" : undefined}
          >
            <SettingsIcon size={18} />
            <span>Cài đặt hệ thống</span>
          </NavLink>
          <button
            className="collapse-button"
            onClick={() => setCollapsed(!collapsed)}
            aria-label={collapsed ? "Mở rộng thanh bên" : "Thu gọn thanh bên"}
          >
            <ChevronsLeft
              size={16}
              style={{ transform: collapsed ? "rotate(180deg)" : undefined }}
            />
            <span>Thu gọn thanh bên</span>
          </button>
        </div>
      </aside>
      <div className="app-main">
        <header className="topbar">
          <button
            className="icon-btn mobile-menu"
            onClick={() => setMobile(!mobile)}
            aria-label="Mở menu"
          >
            <Menu size={21} />
          </button>
          <div className="breadcrumb">
            <span>Không gian làm việc</span>
            <ChevronRight size={13} />
            <strong>{title}</strong>
          </div>
          <div className="topbar-actions">
            <form
              className="header-search"
              onSubmit={(e) => {
                e.preventDefault();
                navigate("/transactions?q=" + encodeURIComponent(search));
              }}
            >
              <Search size={16} />
              <input
                placeholder="Tìm kiếm giao dịch…"
                aria-label="Mở tìm kiếm giao dịch"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
              <kbd>↵</kbd>
            </form>
            <button
              className="icon-btn theme-btn"
              onClick={() => setTheme(theme === "light" ? "dark" : "light")}
              aria-label="Chuyển giao diện"
            >
              {theme === "light" ? <Moon size={18} /> : <Sun size={18} />}
            </button>
            <button
              className="icon-btn notification-button"
              onClick={() => navigate("/alerts")}
              aria-label="Mở trung tâm cảnh báo"
            >
              <Bell size={19} />
              {!!stats.data?.open_alerts &&
                settings.data?.general.analyst_alerts !== false && <i />}
            </button>
            <span className="topbar-divider" />
            <div className="user-profile">
              <span className="avatar">{user.name[0]}</span>
              <div>
                <strong>{user.name}</strong>
                <small>
                  {user.role === "admin"
                    ? "Quản trị viên"
                    : "Chuyên viên phân tích"}
                </small>
              </div>
            </div>
            <button
              className="icon-btn"
              aria-label="Đăng xuất"
              title="Đăng xuất"
              onClick={() => logout()}
            >
              <LogOut size={17} />
            </button>
          </div>
        </header>
        <main>
          <motion.div
            key={location.pathname}
            initial={reduce ? {} : { opacity: 0, y: 5 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.18 }}
          >
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/transactions" element={<Transactions />} />
              <Route path="/detection" element={<Detection />} />
              <Route path="/alerts" element={<Alerts />} />
              <Route path="/analytics" element={<Dashboard analytics />} />
              <Route path="/evaluation" element={<ModelEvaluation />} />
              <Route path="/rules" element={<Rules />} />
              <Route
                path="/models"
                element={
                  <Protected>
                    <ModelManagement />
                  </Protected>
                }
              />
              <Route
                path="/users"
                element={
                  <Protected>
                    <Users />
                  </Protected>
                }
              />
              <Route
                path="/audit"
                element={
                  <Protected>
                    <Audit />
                  </Protected>
                }
              />
              <Route
                path="/settings"
                element={<Settings theme={theme} onTheme={setTheme} />}
              />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </motion.div>
        </main>
      </div>
    </div>
    </ChatProvider>
  );
}
export default function App() {
  return (
    <AuthProvider>
      <ToastProvider>
        <Shell />
      </ToastProvider>
    </AuthProvider>
  );
}
