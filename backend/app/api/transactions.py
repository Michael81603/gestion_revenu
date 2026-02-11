from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import select, and_
import datetime as dt
from app.core.db import get_db
from app.api.deps import get_current_user
from app.models import Transaction, Account
from app.schemas.transaction import TransactionCreate, TransactionOut

router = APIRouter(prefix="/transactions", tags=["transactions"])

@router.get("", response_model=list[TransactionOut])
def list_transactions(
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
    date_from: dt.date | None = Query(default=None),
    date_to: dt.date | None = Query(default=None),
    category_id: int | None = Query(default=None),
    type: str | None = Query(default=None),
):
    q = select(Transaction).where(Transaction.user_id == user.id)
    if date_from:
        q = q.where(Transaction.date >= date_from)
    if date_to:
        q = q.where(Transaction.date <= date_to)
    if category_id is not None:
        q = q.where(Transaction.category_id == category_id)
    if type:
        q = q.where(Transaction.type == type)
    q = q.order_by(Transaction.date.desc(), Transaction.id.desc())
    return db.scalars(q).all()

@router.post("", response_model=TransactionOut)
def create_transaction(payload: TransactionCreate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    acc = db.scalar(select(Account).where(Account.id == payload.account_id, Account.user_id == user.id))
    if not acc:
        raise HTTPException(status_code=400, detail="Invalid account")
    tx = Transaction(
        user_id=user.id,
        account_id=payload.account_id,
        category_id=payload.category_id,
        type=payload.type,
        amount=payload.amount,
        description=payload.description,
        date=payload.date,
        is_recurring=payload.is_recurring,
        recur_every_days=payload.recur_every_days if payload.is_recurring else None,
    )
    # Update account balance (simple rule)
    if payload.type == "income":
        acc.balance = float(acc.balance) + float(payload.amount)
    else:
        acc.balance = float(acc.balance) - float(payload.amount)
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx

@router.delete("/{tx_id}")
def delete_transaction(tx_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    tx = db.scalar(select(Transaction).where(Transaction.id == tx_id, Transaction.user_id == user.id))
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")
    db.delete(tx)
    db.commit()
    return {"message": "deleted"}
