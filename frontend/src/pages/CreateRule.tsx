import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { Loader2, Plus, ShieldCheck } from "lucide-react";
import { api, errorText, useAuth } from "../api";
import { Modal, useToast } from "../components";

export default function CreateRule() {
  const { user } = useAuth(),
    client = useQueryClient(),
    toast = useToast();
  const [open, setOpen] = useState(false),
    [busy, setBusy] = useState(false);
  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    setBusy(true);
    try {
      await api.post("/rules", {
        code: values.get("code"),
        name: values.get("name"),
        condition: values.get("condition"),
        threshold: Number(values.get("threshold")),
        weight: Number(values.get("weight")),
        enabled: true,
      });
      client.invalidateQueries({ queryKey: ["/rules"] });
      setOpen(false);
      toast("Đã tạo luật và lưu phiên bản cấu hình đầu tiên.");
    } catch (error) {
      toast(errorText(error), true);
    } finally {
      setBusy(false);
    }
  }
  if (user?.role !== "admin") return null;
  return (
    <>
      <button className="btn primary" onClick={() => setOpen(true)}>
        <Plus size={16} />
        Thêm luật
      </button>
      {open && (
        <Modal
          title="Tạo luật nghiệp vụ"
          onClose={() => !busy && setOpen(false)}
        >
          <form className="stack-form" onSubmit={submit}>
            <div className="form-grid">
              <label>
                Mã luật
                <input
                  name="code"
                  placeholder="Ví dụ: R008"
                  required
                  pattern="R[0-9]{3}"
                  maxLength={4}
                />
              </label>
              <label>
                Tên luật
                <input name="name" minLength={3} maxLength={180} required />
              </label>
            </div>
            <label>
              Điều kiện được hỗ trợ
              <select name="condition">
                <option value="R001">Giá trị giao dịch lớn hơn ngưỡng</option>
                <option value="R006">
                  Chuyển/rút tiền và giá trị lớn hơn ngưỡng
                </option>
              </select>
            </label>
            <div className="form-grid">
              <label>
                Ngưỡng số tiền
                <input
                  name="threshold"
                  type="number"
                  min="0"
                  max="1000000000000000"
                  step="any"
                  required
                />
              </label>
              <label>
                Trọng số (0–100)
                <input
                  name="weight"
                  type="number"
                  min="0"
                  max="100"
                  step="1"
                  required
                  defaultValue="20"
                />
              </label>
            </div>
            <div className="info-box">
              <ShieldCheck size={18} />
              <p>
                Chỉ sử dụng các điều kiện định sẵn. Luật mới áp dụng cho giao
                dịch phân tích tiếp theo; cần kiểm định hiệu quả với dữ liệu phù
                hợp.
              </p>
            </div>
            <div className="modal-actions">
              <button
                type="button"
                className="btn"
                onClick={() => setOpen(false)}
              >
                Hủy
              </button>
              <button className="btn primary" disabled={busy}>
                {busy && <Loader2 size={15} className="spin" />}Tạo luật
              </button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
