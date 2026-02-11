from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.core.db import get_db
from app.api.deps import get_current_user
from app.models import Account
from app.schemas.account import AccountCreate, AccountOut

router = APIRouter(prefix="/accounts", tags=["accounts"])

@router.get("", response_model=list[AccountOut])
def list_accounts(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return db.scalars(select(Account).where(Account.user_id == user.id).order_by(Account.id.desc())).all()

@router.post("", response_model=AccountOut)
def create_account(payload: AccountCreate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    acc = Account(user_id=user.id, name=payload.name, kind=payload.kind, balance=payload.balance)
    db.add(acc)
    db.commit()
    db.refresh(acc)
    return acc
