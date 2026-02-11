from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select, update, delete
from app.core.db import get_db
from app.api.deps import get_current_user
from app.models import Category, Budget, Transaction
from app.schemas.category import CategoryCreate, CategoryOut

router = APIRouter(prefix="/categories", tags=["categories"])

@router.get("", response_model=list[CategoryOut])
def list_categories(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return db.scalars(select(Category).where(Category.user_id == user.id).order_by(Category.id.desc())).all()

@router.post("", response_model=CategoryOut)
def create_category(payload: CategoryCreate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    cat = Category(user_id=user.id, name=payload.name, type=payload.type, color=payload.color)
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat

@router.delete("/{category_id}")
def delete_category(category_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    cat = db.scalar(select(Category).where(Category.id == category_id, Category.user_id == user.id))
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found")
    # Remove related budgets and detach category from transactions
    db.execute(delete(Budget).where(Budget.category_id == category_id, Budget.user_id == user.id))
    db.execute(update(Transaction).where(Transaction.category_id == category_id, Transaction.user_id == user.id).values(category_id=None))
    db.delete(cat)
    db.commit()
    return {"message": "deleted"}
