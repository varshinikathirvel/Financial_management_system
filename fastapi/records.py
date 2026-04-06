from datetime import date, timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import Date, cast, func
from sqlalchemy.orm import Session

from database import get_db
import models
import schema
from user import require_roles


router = APIRouter(prefix="/records", tags=["Records"])


def _serialize_record(record: models.financial_records) -> schema.RecordOut:
    return schema.RecordOut.model_validate(
        {
            "id": record.id,
            "created_by": record.created_by,
            "amount": Decimal(record.amount),
            "type": record.type.value if hasattr(record.type, "value") else str(record.type),
            "category": record.category,
            "date": record.date,
            "notes": record.notes or "",
            "isactive": record.isactive,
            "isdeleted": record.isdeleted,
            "createdOn": record.createdOn,
        }
    )


def _get_record_or_404(record_id: int, db: Session) -> models.financial_records:
    record = (
        db.query(models.financial_records)
        .filter(models.financial_records.id == record_id, models.financial_records.isdeleted.is_(False))
        .first()
    )
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    return record


@router.post("/", response_model=schema.RecordOut, status_code=status.HTTP_201_CREATED)
def create_record(
    payload: schema.RecordCreate,
    db: Session = Depends(get_db),
    current_user: models.createuser = Depends(require_roles(schema.RoleEnum.admin)),
):
    record = models.financial_records(
        created_by=current_user.email,
        amount=payload.amount,
        type=models.Usertype(payload.type.value),
        category=payload.category,
        date=payload.date.isoformat(),
        notes=payload.notes,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return _serialize_record(record)


@router.get("/", response_model=list[schema.RecordOut])
def list_records(
    db: Session = Depends(get_db),
    current_user: models.createuser = Depends(require_roles(schema.RoleEnum.analyst, schema.RoleEnum.admin)),
    record_type: schema.TypeEnum | None = Query(default=None, alias="type"),
    category: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    search: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    query = db.query(models.financial_records).filter(models.financial_records.isdeleted.is_(False))

    if record_type:
        query = query.filter(models.financial_records.type == models.Usertype(record_type.value))
    if category:
        query = query.filter(models.financial_records.category == category)
    if start_date:
        query = query.filter(cast(models.financial_records.date, Date) >= start_date)
    if end_date:
        query = query.filter(cast(models.financial_records.date, Date) <= end_date)
    if search:
        query = query.filter(models.financial_records.notes.ilike(f"%{search}%"))

    records = (
        query.order_by(models.financial_records.createdOn.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [_serialize_record(record) for record in records]


@router.get("/dashboard/summary", response_model=schema.DashboardSummary)
def get_dashboard_summary(
    db: Session = Depends(get_db),
    current_user: models.createuser = Depends(
        require_roles(schema.RoleEnum.viewer, schema.RoleEnum.analyst, schema.RoleEnum.admin)
    ),
    days: int = Query(default=30, ge=7, le=365),
):
    all_records = (
        db.query(models.financial_records)
        .filter(models.financial_records.isdeleted.is_(False))
        .order_by(models.financial_records.createdOn.desc())
        .all()
    )

    total_income = Decimal("0")
    total_expenses = Decimal("0")
    category_map: dict[str, Decimal] = {}
    trend_map: dict[str, dict[str, Decimal]] = {}
    recent_cutoff = date.today() - timedelta(days=days)
    recent_records: list[models.financial_records] = []

    for record in all_records:
        amount = Decimal(record.amount)
        type_name = record.type.value if hasattr(record.type, "value") else str(record.type)

        if type_name == schema.TypeEnum.income.value:
            total_income += amount
        else:
            total_expenses += amount

        category_map[record.category] = category_map.get(record.category, Decimal("0")) + amount

        try:
            record_date = date.fromisoformat(record.date)
        except ValueError:
            continue

        if record_date >= recent_cutoff and len(recent_records) < 5:
            recent_records.append(record)

        period = record_date.strftime("%Y-%m")
        if period not in trend_map:
            trend_map[period] = {"income": Decimal("0"), "expense": Decimal("0")}
        trend_map[period][type_name] += amount

    return schema.DashboardSummary(
        total_income=total_income,
        total_expenses=total_expenses,
        net_balance=total_income - total_expenses,
        category_totals=[
            schema.CategorySummary(category=category, total=total)
            for category, total in sorted(category_map.items(), key=lambda item: item[1], reverse=True)
        ],
        recent_activity=[_serialize_record(record) for record in recent_records],
        monthly_trends=[
            schema.TrendSummary(
                period=period,
                income=values["income"],
                expense=values["expense"],
                net=values["income"] - values["expense"],
            )
            for period, values in sorted(trend_map.items())
        ],
    )


@router.get("/{record_id}", response_model=schema.RecordOut)
def get_record(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: models.createuser = Depends(require_roles(schema.RoleEnum.analyst, schema.RoleEnum.admin)),
):
    return _serialize_record(_get_record_or_404(record_id, db))


@router.put("/{record_id}", response_model=schema.RecordOut)
def update_record(
    record_id: int,
    payload: schema.RecordUpdate,
    db: Session = Depends(get_db),
    current_user: models.createuser = Depends(require_roles(schema.RoleEnum.admin)),
):
    record = _get_record_or_404(record_id, db)
    updates = payload.model_dump(exclude_unset=True)

    if "amount" in updates:
        record.amount = updates["amount"]
    if "type" in updates:
        record.type = models.Usertype(updates["type"].value)
    if "category" in updates:
        record.category = updates["category"]
    if "date" in updates:
        record.date = updates["date"].isoformat()
    if "notes" in updates:
        record.notes = updates["notes"]

    db.commit()
    db.refresh(record)
    return _serialize_record(record)


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_record(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: models.createuser = Depends(require_roles(schema.RoleEnum.admin)),
):
    record = _get_record_or_404(record_id, db)
    record.isdeleted = True
    record.isactive = False
    db.commit()
    return None
