from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import select, func
import datetime as dt
from app.core.db import get_db
from app.api.deps import get_current_user
from app.models import Budget, Transaction, Category
from app.schemas.budget import BudgetCreate, BudgetOut, BudgetStatus

router = APIRouter(prefix="/budgets", tags=["budgets"])

def month_start(d: dt.date) -> dt.date:
    return dt.date(d.year, d.month, 1)

@router.get("", response_model=list[BudgetOut])
def list_budgets(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return db.scalars(select(Budget).where(Budget.user_id == user.id).order_by(Budget.month.desc())).all()

@router.post("", response_model=BudgetOut)
def upsert_budget(payload: BudgetCreate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    m = month_start(payload.month)
    cat = db.scalar(select(Category).where(Category.id == payload.category_id, Category.user_id == user.id))
    if not cat:
        raise HTTPException(status_code=400, detail="Invalid category")
    existing = db.scalar(select(Budget).where(Budget.user_id == user.id, Budget.category_id == payload.category_id, Budget.month == m))
    if existing:
        existing.limit_amount = payload.limit_amount
        db.commit()
        db.refresh(existing)
        return existing
    b = Budget(user_id=user.id, category_id=payload.category_id, month=m, limit_amount=payload.limit_amount)
    db.add(b)
    db.commit()
    db.refresh(b)
    return b

@router.get("/status", response_model=list[BudgetStatus])
def budgets_status(
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
    month: dt.date = Query(..., description="Any day in the month; will be normalized to 1st day"),
):
    m = month_start(month)
    next_m = (m.replace(day=28) + dt.timedelta(days=4)).replace(day=1)  # next month start
    # For each budget category: compute spent expense in that month
    budgets = db.scalars(select(Budget).where(Budget.user_id == user.id, Budget.month == m)).all()
    results = []
    for b in budgets:
        spent = db.scalar(
            select(func.coalesce(func.sum(Transaction.amount), 0))
            .where(
                Transaction.user_id == user.id,
                Transaction.type == "expense",
                Transaction.category_id == b.category_id,
                Transaction.date >= m,
                Transaction.date < next_m,
            )
        ) or 0
        limit_amt = float(b.limit_amount)
        spent_f = float(spent)
        remaining = limit_amt - spent_f
        results.append(BudgetStatus(
            category_id=b.category_id,
            month=m,
            limit_amount=limit_amt,
            spent_amount=spent_f,
            remaining=remaining,
            exceeded=spent_f > limit_amt
        ))
    return results
