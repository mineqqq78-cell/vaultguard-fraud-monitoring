import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import App from "../App";
import { api } from "../api";
import { cloneElement } from "react";

// jsdom không có layout. Chỉ cố định kích thước container cho test tương tác,
// không xem đây là kiểm thử kích thước/hiển thị của trình duyệt.
vi.mock("recharts", async () => {
  const actual = await vi.importActual<typeof import("recharts")>("recharts");
  return {
    ...actual,
    ResponsiveContainer: ({ children }: any) => (
      <div>{cloneElement(children, { width: 800, height: 230 })}</div>
    ),
  };
});

// Chỉ là fixture kiểm thử DOM, lấy từ API local thật. Không đưa vào sản phẩm.
const fixture = JSON.parse(
  readFileSync(
    resolve(process.cwd(), "../outputs/reports/ui_fixture.json"),
    "utf8",
  ),
);
let post: ReturnType<typeof vi.spyOn>, patch: ReturnType<typeof vi.spyOn>;
beforeEach(() => {
  vi.spyOn(api, "get").mockImplementation(
    async (path: string, config?: any) => {
      if (path.startsWith("/transactions/") && !path.includes("export"))
        return { data: fixture["/transactions"].items[0] } as any;
      if (path.includes("/history")) return { data: [] } as any;
      if (path.startsWith("/alerts/"))
        return {
          data: { ...fixture["/alerts"].items[0], notes: [], history: [] },
        } as any;
      return { data: fixture[path] ?? {} } as any;
    },
  );
  post = vi
    .spyOn(api, "post")
    .mockImplementation(async (path: string, body?: any) => {
      if (path === "/auth/login")
        return {
          data: { user: fixture.user, access_token: "DOM-test-fixture-only" },
        } as any;
      if (path === "/detection/predict")
        return { data: fixture["/transactions"].items[0] } as any;
      if (path === "/transactions/import")
        return { data: { rows: 2, id: 999, status: "hoan_thanh" } } as any;
      if (path === "/chat")
        return {
          data: {
            reply: "Hệ thống hiện có 12.000 giao dịch và 241 cảnh báo.",
            model: "gemini-2.5-flash",
            context_summary: {
              total_transactions: 12000,
              open_alerts: 241,
              alert_id: body?.alert_id ?? null,
              transaction_id: body?.transaction_id ?? null,
            },
          },
        } as any;
      return { data: { message: "Đã lưu", items: [] } } as any;
    });
  patch = vi
    .spyOn(api, "patch")
    .mockResolvedValue({ data: { message: "Đã lưu" } } as any);
});
function mount() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <App />
      </MemoryRouter>
    </QueryClientProvider>,
  );
  return userEvent.setup();
}
async function login() {
  const user = mount();
  await user.type(screen.getByLabelText("Mật khẩu"), "DOM-TestOnly42");
  await user.click(
    screen.getByRole("button", { name: "Đăng nhập", exact: true }),
  );
  await screen.findByRole("heading", { name: "Tổng quan rủi ro", exact: true });
  return user;
}

describe("Các tương tác React với hợp đồng API", () => {
  it("ẩn/hiện mật khẩu và đăng nhập đúng trường", async () => {
    const user = mount();
    const password = screen.getByLabelText("Mật khẩu");
    expect(password).toHaveAttribute("type", "password");
    await user.click(screen.getByRole("button", { name: "Hiện mật khẩu" }));
    expect(password).toHaveAttribute("type", "text");
    await user.type(password, "DOM-TestOnly42");
    await user.click(
      screen.getByRole("button", { name: "Đăng nhập", exact: true }),
    );
    expect(post).toHaveBeenCalledWith("/auth/login", {
      email: "admin@vaultguard.local",
      password: "DOM-TestOnly42",
    });
    await screen.findByRole("heading", { name: "Tổng quan rủi ro" });
  });
  it("hiện lỗi đăng nhập và cho phép thử lại", async () => {
    post.mockRejectedValueOnce(new Error("Thông tin đăng nhập không hợp lệ."));
    const user = mount();
    await user.type(screen.getByLabelText("Mật khẩu"), "Incorrect-UnitOnly");
    await user.click(
      screen.getByRole("button", { name: "Đăng nhập", exact: true }),
    );
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Thông tin đăng nhập không hợp lệ.",
    );
    expect(
      screen.getByRole("button", { name: "Đăng nhập", exact: true }),
    ).toBeEnabled();
  });
  it("dashboard hiển thị số giao dịch lấy từ API", async () => {
    await login();
    await waitFor(() =>
      expect(
        screen.getAllByText(
          new Intl.NumberFormat("vi-VN").format(
            fixture["/dashboard"].total_transactions,
          ),
        ).length,
      ).toBeGreaterThan(0),
    );
    expect(screen.getByText("Giao dịch cần chú ý")).toBeInTheDocument();
  });
  it("điều hướng đến mọi trang đã triển khai", async () => {
    const user = await login();
    for (const [nav, title] of [
      ["Quản lý giao dịch", "Quản lý giao dịch"],
      ["Phát hiện gian lận", "Phát hiện gian lận"],
      ["Trung tâm cảnh báo", "Trung tâm cảnh báo"],
      ["Phân tích thống kê", "Phân tích thống kê"],
      ["Đánh giá mô hình", "Đánh giá mô hình"],
      ["Luật nghiệp vụ", "Luật nghiệp vụ"],
      ["Quản lý mô hình", "Quản lý mô hình"],
      ["Người dùng", "Người dùng"],
      ["Nhật ký hoạt động", "Nhật ký hoạt động"],
      ["Cài đặt hệ thống", "Cài đặt hệ thống"],
    ]) {
      await user.click(
        screen.getByRole("link", { name: new RegExp("^" + nav) }),
      );
      expect(
        await screen.findByRole("heading", {
          name: title,
          exact: true,
          level: 1,
        }),
      ).toBeInTheDocument();
    }
  });
  it("tìm kiếm ở header chuyển đến bộ lọc giao dịch", async () => {
    const user = await login();
    await user.type(
      screen.getByRole("textbox", { name: "Mở tìm kiếm giao dịch" }),
      "C123456{Enter}",
    );
    const search = await screen.findByRole("textbox", {
      name: "Tìm mã giao dịch, tài khoản gửi hoặc nhận…",
    });
    expect(search).toHaveValue("C123456");
    await waitFor(() =>
      expect(api.get).toHaveBeenCalledWith(
        "/transactions",
        expect.objectContaining({
          params: expect.objectContaining({ q: "C123456" }),
        }),
      ),
    );
  });
  it("form phân tích gửi đầu vào, hiển thị kết quả và yếu tố ảnh hưởng", async () => {
    const user = await login();
    await user.click(
      screen.getByRole("link", { name: "Phát hiện gian lận", exact: true }),
    );
    await user.type(screen.getByLabelText(/Giá trị giao dịch/), "1000");
    await user.type(screen.getByLabelText(/Tài khoản gửi/), "CunitOrigin");
    await user.type(screen.getByLabelText(/Tài khoản nhận/), "CunitDest");
    await user.click(
      screen.getByRole("button", { name: "Phân tích rủi ro", exact: true }),
    );
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        "/detection/predict",
        expect.objectContaining({
          amount: 1000,
          nameOrig: "CunitOrigin",
          nameDest: "CunitDest",
          step: 1,
          type: "TRANSFER",
        }),
      ),
    );
    expect(
      await screen.findByText("Yếu tố ảnh hưởng đến dự đoán"),
    ).toBeInTheDocument();
    expect(screen.getByText("Xác suất ML")).toBeInTheDocument();
  });
  it("chỉnh sửa luật và ghi cấu hình qua API", async () => {
    const user = await login();
    await user.click(
      screen.getByRole("link", { name: "Luật nghiệp vụ", exact: true }),
    );
    await user.click(
      (await screen.findAllByRole("button", { name: "Chỉnh sửa" }))[0],
    );
    const dialog = screen.getByRole("dialog");
    const threshold = within(dialog).getByLabelText("Giá trị ngưỡng");
    await user.clear(threshold);
    await user.type(threshold, "123456");
    await user.click(
      within(dialog).getByRole("button", { name: "Lưu phiên bản mới" }),
    );
    await waitFor(() =>
      expect(patch).toHaveBeenCalledWith(
        "/rules/" + fixture["/rules"][0].id,
        expect.objectContaining({ threshold: 123456 }),
      ),
    );
  });
  it("tạo luật bằng điều kiện định sẵn", async () => {
    const user = await login();
    await user.click(
      screen.getByRole("link", { name: "Luật nghiệp vụ", exact: true }),
    );
    await user.click(await screen.findByRole("button", { name: "Thêm luật" }));
    const dialog = screen.getByRole("dialog");
    await user.type(within(dialog).getByLabelText("Mã luật"), "R008");
    await user.type(
      within(dialog).getByLabelText("Tên luật"),
      "Luật DOM kiểm thử",
    );
    await user.type(within(dialog).getByLabelText("Ngưỡng số tiền"), "500000");
    await user.click(within(dialog).getByRole("button", { name: "Tạo luật" }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        "/rules",
        expect.objectContaining({
          code: "R008",
          condition: "R001",
          threshold: 500000,
        }),
      ),
    );
  });
  it("đổi theme và đăng xuất", async () => {
    const user = await login();
    await user.click(screen.getByRole("button", { name: "Chuyển giao diện" }));
    expect(document.documentElement.dataset.theme).toBe("dark");
    await user.click(
      screen.getByRole("button", { name: "Đăng xuất", exact: true }),
    );
    expect(
      await screen.findByRole("heading", { name: "Đăng nhập VaultGuard" }),
    ).toBeInTheDocument();
    expect(post).toHaveBeenCalledWith("/auth/logout");
  });
  it("nhập tệp CSV và gửi FormData", async () => {
    const user = await login();
    await user.click(
      screen.getByRole("link", { name: "Quản lý giao dịch", exact: true }),
    );
    await user.click(
      await screen.findByRole("button", { name: "Nhập giao dịch" }),
    );
    const dialog = screen.getByRole("dialog");
    const input = dialog.querySelector("input[type=file]") as HTMLInputElement;
    const file = new File(
      ["step,type,amount,nameOrig,nameDest\n1,TRANSFER,100,Cunit1,Cunit2"],
      "unit-only.csv",
      { type: "text/csv" },
    );
    await user.upload(input, file);
    expect(within(dialog).getByText("unit-only.csv")).toBeInTheDocument();
    await user.click(
      within(dialog).getByRole("button", { name: "Kiểm tra & nhập dữ liệu" }),
    );
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        "/transactions/import",
        expect.any(FormData),
      ),
    );
  });
  it("mở chi tiết giao dịch và hiển thị kết quả đã lưu", async () => {
    const user = await login();
    await user.click(
      screen.getByRole("link", { name: "Quản lý giao dịch", exact: true }),
    );
    const code = fixture["/transactions"].items[0].code;
    await user.click(
      await screen.findByRole("button", { name: code, exact: true }),
    );
    const dialog = await screen.findByRole("dialog");
    expect(await within(dialog).findByText("Xác suất ML")).toBeInTheDocument();
    expect(
      within(dialog).getByText("Yếu tố ảnh hưởng đến dự đoán"),
    ).toBeInTheDocument();
  });
  it("lưu trạng thái cảnh báo và ghi chú điều tra", async () => {
    const user = await login();
    await user.click(screen.getByRole("link", { name: /^Trung tâm cảnh báo/ }));
    const alert = fixture["/alerts"].items[0];
    await user.click(
      await screen.findByRole("button", {
        name: "Mở cảnh báo " + alert.id,
        exact: true,
      }),
    );
    const dialog = screen.getByRole("dialog");
    await user.selectOptions(
      await within(dialog).findByLabelText("Trạng thái"),
      "dang_xem_xet",
    );
    await user.click(
      within(dialog).getByRole("button", { name: "Lưu cập nhật" }),
    );
    await waitFor(() =>
      expect(patch).toHaveBeenCalledWith(
        "/alerts/" + alert.id,
        expect.objectContaining({ status: "dang_xem_xet" }),
      ),
    );
    await user.type(
      within(dialog).getByLabelText("Nội dung ghi chú"),
      "Ghi chú DOM kiểm thử",
    );
    await user.click(
      within(dialog).getByRole("button", { name: "Thêm ghi chú" }),
    );
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(`/alerts/${alert.id}/notes`, {
        content: "Ghi chú DOM kiểm thử",
      }),
    );
  });

  it("trợ lý AI mở khung chat, gửi câu hỏi và hiển thị phản hồi", async () => {
    const user = await login();
    await user.click(screen.getByRole("button", { name: "Mở trợ lý AI" }));
    const dialog = screen.getByRole("dialog", { name: "Trợ lý AI VaultGuard" });
    await user.type(
      within(dialog).getByLabelText("Câu hỏi cho trợ lý AI"),
      "Có bao nhiêu giao dịch?",
    );
    await user.click(
      within(dialog).getByRole("button", { name: "Gửi câu hỏi" }),
    );
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        "/chat",
        expect.objectContaining({ message: "Có bao nhiêu giao dịch?" }),
      ),
    );
    await within(dialog).findByText(
      "Hệ thống hiện có 12.000 giao dịch và 241 cảnh báo.",
    );
  });

  it("nút Hỏi AI ở chi tiết cảnh báo gửi ngữ cảnh alert_id", async () => {
    const user = await login();
    await user.click(screen.getByRole("link", { name: /^Trung tâm cảnh báo/ }));
    const alert = fixture["/alerts"].items[0];
    await user.click(
      await screen.findByRole("button", {
        name: "Mở cảnh báo " + alert.id,
        exact: true,
      }),
    );
    await user.click(await screen.findByRole("button", { name: "Hỏi AI" }));
    await waitFor(() =>
      expect(post).toHaveBeenCalledWith(
        "/chat",
        expect.objectContaining({ alert_id: alert.id }),
      ),
    );
    const chatDialog = screen.getByRole("dialog", {
      name: "Trợ lý AI VaultGuard",
    });
    await within(chatDialog).findByText(
      "Hệ thống hiện có 12.000 giao dịch và 241 cảnh báo.",
    );
  });
});
