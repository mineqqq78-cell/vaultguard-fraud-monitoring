import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useQueryClient } from "@tanstack/react-query";
import {
  ArrowRight,
  BrainCircuit,
  CheckCircle2,
  Info,
  Loader2,
  ScanLine,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { api, errorText, useData } from "../api";
import type { Transaction } from "../types";
import { Card, PageHeading, TYPES, useToast } from "../components";
import { PredictionResult } from "./Transactions";

const schema = z.object({
  type: z.enum(["TRANSFER", "CASH_OUT", "PAYMENT", "CASH_IN", "DEBIT"]),
  amount: z
    .number({ error: "Giá trị phải là số hợp lệ." })
    .min(0, "Giá trị không được âm.")
    .max(1e15, "Giá trị quá lớn."),
  step: z
    .number({ error: "Step phải là số hợp lệ." })
    .int("Step phải là số nguyên.")
    .min(1, "Step phải từ 1 trở lên.")
    .max(1000000, "Step không vượt quá 1.000.000."),
  nameOrig: z
    .string()
    .min(1, "Nhập tài khoản gửi.")
    .max(64, "Mã tài khoản tối đa 64 ký tự.")
    .regex(/^[A-Za-z0-9_-]+$/, "Chỉ dùng chữ, số, _ và -."),
  nameDest: z
    .string()
    .min(1, "Nhập tài khoản nhận.")
    .max(64, "Mã tài khoản tối đa 64 ký tự.")
    .regex(/^[A-Za-z0-9_-]+$/, "Chỉ dùng chữ, số, _ và -."),
});
type Form = z.infer<typeof schema>;
export default function Detection() {
  const toast = useToast(),
    client = useQueryClient();
  const [result, setResult] = useState<Transaction | null>(null);
  const models = useData<{ loaded: boolean; active: string }>("/models");
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<Form>({
    resolver: zodResolver(schema),
    defaultValues: { type: "TRANSFER", step: 1 },
  });
  async function submit(values: Form) {
    setResult(null);
    try {
      const { data } = await api.post("/detection/predict", values);
      setResult(data);
      client.invalidateQueries({ queryKey: ["/dashboard"] });
      toast("Đã phân tích và lưu kết quả giao dịch.");
    } catch (e) {
      toast(errorText(e), true);
    }
  }
  return (
    <>
      <PageHeading
        eyebrow="HYBRID RISK ENGINE"
        title="Phát hiện gian lận"
        description="Kết hợp học máy và luật nghiệp vụ để đánh giá một giao dịch."
      />
      <div className="detection-layout">
        <div>
          <Card
            title="Thông tin giao dịch"
            description="Chỉ sử dụng thông tin có sẵn tại thời điểm giao dịch"
            action={
              <span className="subtle-icon">
                <ScanLine size={20} />
              </span>
            }
          >
            <form className="padded-form" onSubmit={handleSubmit(submit)}>
              <label>
                Loại giao dịch <span>*</span>
                <select {...register("type")}>
                  {Object.entries(TYPES).map(([k, v]) => (
                    <option key={k} value={k}>
                      {v} · {k}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Giá trị giao dịch <span>*</span>
                <div className="input-suffix">
                  <input
                    placeholder="Nhập số tiền giao dịch"
                    type="number"
                    step="0.01"
                    min="0"
                    {...register("amount", { valueAsNumber: true })}
                  />
                  <span>PaySim</span>
                </div>
                {errors.amount && (
                  <small className="field-error">{errors.amount.message}</small>
                )}
              </label>
              <div className="form-grid">
                <label>
                  Tài khoản gửi <span>*</span>
                  <input
                    placeholder="Ví dụ: C123456789"
                    {...register("nameOrig")}
                  />
                  {errors.nameOrig && (
                    <small className="field-error">
                      {errors.nameOrig.message}
                    </small>
                  )}
                </label>
                <label>
                  Tài khoản nhận <span>*</span>
                  <input
                    placeholder="Ví dụ: C987654321"
                    {...register("nameDest")}
                  />
                  {errors.nameDest && (
                    <small className="field-error">
                      {errors.nameDest.message}
                    </small>
                  )}
                </label>
              </div>
              <label>
                Thời điểm mô phỏng (step) <span>*</span>
                <input
                  type="number"
                  min="1"
                  {...register("step", { valueAsNumber: true })}
                />
                <small>
                  1 step tương ứng 1 giờ trong PaySim. Không phải thời gian
                  thực.
                </small>
                {errors.step && (
                  <small className="field-error">{errors.step.message}</small>
                )}
              </label>
              <div className="info-box">
                <Info size={17} />
                <p>
                  Dữ liệu nhập tay được lưu riêng với nguồn PaySim. Điểm cao là
                  dấu hiệu cần xác minh, chưa phải kết luận gian lận.
                </p>
              </div>
              <button
                className="btn primary full large"
                disabled={isSubmitting || !models.data?.loaded}
              >
                {isSubmitting ? (
                  <Loader2 className="spin" size={18} />
                ) : (
                  <Sparkles size={18} />
                )}{" "}
                {isSubmitting ? "Đang phân tích…" : "Phân tích rủi ro"}
                <ArrowRight size={17} />
              </button>
              {!models.isPending && !models.data?.loaded && (
                <p className="field-error">
                  Mô hình chưa sẵn sàng. Cần nạp artifact đã huấn luyện.
                </p>
              )}
              <button
                type="button"
                className="text-btn centered"
                onClick={() => {
                  reset();
                  setResult(null);
                }}
              >
                Xóa thông tin đã nhập
              </button>
            </form>
          </Card>
          <div className="engine-steps">
            <span>
              <ScanLine size={16} />
              Kiểm tra đầu vào
            </span>
            <ArrowRight size={13} />
            <span>
              <BrainCircuit size={16} />
              ML + Bộ luật
            </span>
            <ArrowRight size={13} />
            <span>
              <ShieldCheck size={16} />
              Điểm ưu tiên
            </span>
          </div>
        </div>
        <Card
          title="Kết quả phân tích"
          description={
            result
              ? `${result.code} · Kết quả đã được lưu trong hệ thống`
              : "Kết quả xuất hiện sau khi phân tích giao dịch"
          }
          className="result-card"
        >
          {result?.prediction ? (
            <div className="padded">
              <PredictionResult prediction={result.prediction} />
            </div>
          ) : (
            <div className="detection-empty">
              <div className="scanner-art">
                <div className="scanner-ring ring-one" />
                <div className="scanner-ring ring-two" />
                <div className="scanner-center">
                  <ShieldCheck size={44} strokeWidth={1.5} />
                </div>
                <span className="scanner-node node-one">
                  <CheckCircle2 size={17} />
                </span>
                <span className="scanner-node node-two">
                  <BrainCircuit size={19} />
                </span>
                <span className="scanner-node node-three">
                  <ScanLine size={18} />
                </span>
              </div>
              <h3>Sẵn sàng phân tích giao dịch</h3>
              <p>
                Nhập thông tin ở bên trái để nhận đánh giá
                <br />
                từ mô hình học máy và bộ luật nghiệp vụ.
              </p>
              <div className="ready-status">
                <span className="live-dot" />
                {models.data?.loaded
                  ? "Mô hình " + models.data.active + " sẵn sàng"
                  : "Đang kiểm tra mô hình"}
              </div>
            </div>
          )}
        </Card>
      </div>
    </>
  );
}
