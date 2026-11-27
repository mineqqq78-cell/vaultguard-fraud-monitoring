from typing import Literal
from pydantic import BaseModel, Field, ConfigDict

TransactionType = Literal["PAYMENT", "TRANSFER", "CASH_OUT", "CASH_IN", "DEBIT"]


class LoginInput(BaseModel):
    email: str = Field(min_length=3, max_length=180)
    password: str = Field(min_length=1, max_length=256)


class TransactionInput(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    step: int = Field(ge=1, le=1000000, strict=True)
    type: TransactionType
    amount: float = Field(ge=0, le=1e15)
    nameOrig: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    nameDest: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")


class RuleUpdate(BaseModel):
    threshold: float = Field(ge=0, le=1e15, allow_inf_nan=False)
    weight: int = Field(ge=0, le=100)
    enabled: bool


class RuleCreate(RuleUpdate):
    code: str = Field(pattern=r"^R[0-9]{3}$")
    condition: Literal["R001", "R006"]
    name: str = Field(min_length=3, max_length=180)
    description: str = Field(
        default="Luật tùy chỉnh từ điều kiện được hỗ trợ; cần kiểm định riêng.",
        max_length=1000,
    )


class PredictionBatch(BaseModel):
    transactions: list[TransactionInput] = Field(min_length=1, max_length=1000)


class AlertUpdate(BaseModel):
    status: Literal["moi", "dang_xem_xet", "can_xac_minh", "da_xu_ly", "da_dong"]
    conclusion: Literal["chua_xac_dinh", "gian_lan_xac_nhan", "bao_dong_nham"] = (
        "chua_xac_dinh"
    )
    owner_id: int | None = None


class NoteInput(BaseModel):
    content: str = Field(min_length=1, max_length=5000)


class UserInput(BaseModel):
    email: str = Field(
        min_length=5, max_length=180, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$"
    )
    name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=12, max_length=128)
    role: Literal["admin", "analyst"] = "analyst"


class UserUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    role: Literal["admin", "analyst"]
    active: bool
    password: str | None = Field(default=None, min_length=12, max_length=128)


class BatchInput(BaseModel):
    transaction_ids: list[int] = Field(min_length=1, max_length=1000)


class ModelSelect(BaseModel):
    name: Literal["xgboost", "lightgbm", "logistic_regression"]


class SettingsUpdate(BaseModel):
    organization: str = Field(min_length=1, max_length=120)
    analyst_alerts: bool = True


class ChatHistoryItem(BaseModel):
    role: Literal["user", "model"]
    text: str = Field(min_length=1, max_length=2000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    alert_id: int | None = Field(default=None, ge=1)
    transaction_id: int | None = Field(default=None, ge=1)
    history: list[ChatHistoryItem] = Field(default_factory=list, max_length=10)
