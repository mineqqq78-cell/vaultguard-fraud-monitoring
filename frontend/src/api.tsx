import axios from "axios";
import { createContext, useContext, useState, useEffect } from "react";
import type { ReactNode } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import type { ChatResponse, User } from "./types";

export const api = axios.create({ baseURL: "/api", timeout: 120000 });
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (
      error.response?.status === 401 &&
      error.config?.headers?.Authorization
    ) {
      delete api.defaults.headers.common.Authorization;
      window.dispatchEvent(new Event("vaultguard-session-expired"));
    }
    return Promise.reject(error);
  },
);
export function errorText(error: unknown) {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (Array.isArray(detail))
      return detail.map((d: { msg: string }) => d.msg).join("; ");
    return (
      detail ||
      (error.response?.status === 401
        ? "Phiên đăng nhập đã hết hạn."
        : "Không kết nối được máy chủ. Hãy kiểm tra backend.")
    );
  }
  return error instanceof Error
    ? error.message
    : "Không thực hiện được thao tác.";
}
export function useData<T>(
  path: string,
  params: Record<string, unknown> = {},
  enabled = true,
) {
  return useQuery<T>({
    queryKey: [path, params],
    queryFn: async () => (await api.get(path, { params })).data,
    enabled,
  });
}
type Auth = {
  user: User | null;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
};
const AuthContext = createContext<Auth>(null!);
export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const client = useQueryClient();
  useEffect(() => {
    const expire = () => {
      setUser(null);
      client.clear();
    };
    window.addEventListener("vaultguard-session-expired", expire);
    return () =>
      window.removeEventListener("vaultguard-session-expired", expire);
  }, [client]);
  async function login(email: string, password: string) {
    const { data } = await api.post("/auth/login", { email, password });
    api.defaults.headers.common.Authorization = `Bearer ${data.access_token}`;
    setUser(data.user);
  }
  async function logout() {
    try {
      await api.post("/auth/logout");
    } finally {
      delete api.defaults.headers.common.Authorization;
      setUser(null);
      client.clear();
    }
  }
  return (
    <AuthContext.Provider value={{ user, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}
export const useAuth = () => useContext(AuthContext);
export async function download(
  path: string,
  name: string,
  params: Record<string, unknown> = {},
) {
  const response = await api.get(path, { params, responseType: "blob" });
  const url = URL.createObjectURL(response.data);
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
export async function sendChat(payload: {
  message: string;
  alert_id?: number;
  transaction_id?: number;
  history?: { role: "user" | "model"; text: string }[];
}) {
  const { data } = await api.post<ChatResponse>("/chat", payload);
  return data;
}
