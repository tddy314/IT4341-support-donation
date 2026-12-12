from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Nonnegative = Annotated[float, Field(ge=0, allow_inf_nan=False)]
Positive = Annotated[float, Field(gt=0, allow_inf_nan=False)]
Text = Annotated[str, Field(min_length=1, max_length=180)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class EventInput(Input):
    name: Text
    kind: Literal["disaster", "epidemic", "hardship"]
    area: Text
    happened_on: date
    description: str = Field(default="", max_length=3000)


class ConfigInput(Input):
    urgency_days: Positive = 30
    reserve_months: Positive = 3
    history_days: Positive = 30
    interruption_days: Positive = 30


class RoundInput(Input):
    event_id: int = Field(gt=0)
    name: Text
    evaluation_date: date
    target_count: int = Field(default=10, ge=1, le=10000)
    scope: str = Field(default="", max_length=180)
    config: ConfigInput = Field(default_factory=ConfigInput)
    weights: dict[str, Nonnegative] | None = None


class HouseholdInput(Input):
    code: str = Field(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")
    name: str = Field(min_length=1, max_length=120)
    area: Text
    address: str = Field(default="", max_length=250)
    phone: str = Field(default="", max_length=30)


class NeedInput(Input):
    label: str = Field(min_length=1, max_length=100)
    unit: str = Field(min_length=1, max_length=40)
    required: Positive
    available: Nonnegative


class RawInput(Input):
    members: int = Field(ge=1, le=100)
    members_before: int = Field(ge=1, le=100)
    dependents: int = Field(ge=0, le=100)
    income: Nonnegative
    income_before: Nonnegative | None = None
    reserve: Nonnegative
    monthly_cost: Positive
    deadline: date
    needs: list[NeedInput] = Field(min_length=1, max_length=20)
    asset_before: Nonnegative | None = None
    asset_loss: Nonnegative | None = None
    injured: int | None = Field(default=None, ge=0, le=100)
    deceased: int | None = Field(default=None, ge=0, le=100)
    affected: int | None = Field(default=None, ge=0, le=100)
    stopped_days: int | None = Field(default=None, ge=0, le=100000)

    @model_validator(mode="after")
    def consistent_household(self):
        if self.dependents > self.members:
            raise ValueError("Số người phụ thuộc không được vượt số thành viên hiện tại.")
        if self.asset_before is not None and self.asset_loss is not None and self.asset_loss > self.asset_before:
            raise ValueError("Thiệt hại không được vượt giá trị tài sản thiết yếu trước sự kiện.")
        if self.injured is not None and self.deceased is not None and self.injured + self.deceased > self.members_before:
            raise ValueError("Tổng số người bị thương và tử vong không được vượt số thành viên trước sự kiện.")
        if self.affected is not None and self.affected > self.members_before:
            raise ValueError("Số người bị ảnh hưởng không được vượt số thành viên trước sự kiện.")
        return self


class ApplicationInput(Input):
    household_id: int | None = Field(default=None, gt=0)
    household: HouseholdInput | None = None
    data: RawInput
    verified: bool = False
    history_verified: bool = False
    source: str = Field(default="", max_length=250)
    notes: str = Field(default="", max_length=5000)

    @model_validator(mode="after")
    def household_reference(self):
        if (self.household_id is None) == (self.household is None):
            raise ValueError("Chọn một hộ đã có hoặc nhập một hộ mới.")
        return self


class SupportInput(Input):
    household_id: int = Field(gt=0)
    event_id: int = Field(gt=0)
    round_id: int | None = Field(default=None, gt=0)
    received_on: date
    status: Literal["received", "approved"] = "received"
    provider: Text
    content: str = Field(min_length=1, max_length=3000)
    source: str = Field(default="", max_length=250)


class RankInput(Input):
    weights: dict[str, Nonnegative] | None = None
    method: Literal["topsis", "weighted_sum"] = "topsis"


class DecisionInput(Input):
    decision: Literal["pending", "approved", "declined"]
    note: str = Field(default="", max_length=3000)
