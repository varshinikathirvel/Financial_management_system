from datetime import datetime, date as date_type
from decimal import Decimal
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RoleEnum(str, Enum):
    viewer = "viewer"
    analyst = "analyst"
    admin = "admin"


class TypeEnum(str, Enum):
    income = "income"
    expense = "expense"


class TokenData(BaseModel):
    id: str


class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    phone: str = Field(min_length=7, max_length=20)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    role: RoleEnum


class UserOut(BaseModel):
    id: int
    name: str
    phone: str
    email: EmailStr
    role: RoleEnum
    isactive: bool
    isdeleted: bool
    createdOn: datetime

    model_config = ConfigDict(from_attributes=True)


class UserLoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class UserRoleUpdate(BaseModel):
    role: RoleEnum


class UserStatusUpdate(BaseModel):
    isactive: bool


class UserUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    phone: Optional[str] = Field(default=None, min_length=7, max_length=20)
    email: Optional[EmailStr] = None
    password: Optional[str] = Field(default=None, min_length=6, max_length=128)
    role: Optional[RoleEnum] = None
    isactive: Optional[bool] = None


class RecordCreate(BaseModel):
    amount: Decimal = Field(gt=0)
    type: TypeEnum
    category: str = Field(min_length=2, max_length=100)
    date: date_type
    notes: str = Field(default="", max_length=500)


class RecordUpdate(BaseModel):
    amount: Optional[Decimal] = Field(default=None, gt=0)
    type: Optional[TypeEnum] = None
    category: Optional[str] = Field(default=None, min_length=2, max_length=100)
    date: Optional[date_type] = None
    notes: Optional[str] = Field(default=None, max_length=500)


class RecordOut(BaseModel):
    id: int
    created_by: str
    amount: Decimal
    type: TypeEnum
    category: str
    date: str
    notes: str
    isactive: bool
    isdeleted: bool
    createdOn: datetime

    model_config = ConfigDict(from_attributes=True)


class CategorySummary(BaseModel):
    category: str
    total: Decimal


class TrendSummary(BaseModel):
    period: str
    income: Decimal
    expense: Decimal
    net: Decimal


class DashboardSummary(BaseModel):
    total_income: Decimal
    total_expenses: Decimal
    net_balance: Decimal
    category_totals: list[CategorySummary]
    recent_activity: list[RecordOut]
    monthly_trends: list[TrendSummary]
