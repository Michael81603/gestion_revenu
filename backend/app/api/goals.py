from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.core.db import get_db
from app.api.deps import get_current_user
from app.models import SavingsGoal
from app.schemas.goal import GoalCreate, GoalOut

router = APIRouter(prefix="/goals", tags=["goals"])

@router.get("", response_model=list[GoalOut])
def list_goals(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return db.scalars(select(SavingsGoal).where(SavingsGoal.user_id == user.id).order_by(SavingsGoal.id.desc())).all()

@router.post("", response_model=GoalOut)
def create_goal(payload: GoalCreate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    g = SavingsGoal(
        user_id=user.id,
        name=payload.name,
        target_amount=payload.target_amount,
        current_amount=payload.current_amount,
        target_date=payload.target_date,
    )
    db.add(g)
    db.commit()
    db.refresh(g)
    return g

@router.patch("/{goal_id}/add", response_model=GoalOut)
def add_to_goal(goal_id: int, amount: float, db: Session = Depends(get_db), user=Depends(get_current_user)):
    g = db.scalar(select(SavingsGoal).where(SavingsGoal.id == goal_id, SavingsGoal.user_id == user.id))
    if not g:
        raise HTTPException(status_code=404, detail="Goal not found")
    g.current_amount = float(g.current_amount) + float(amount)
    db.commit()
    db.refresh(g)
    return g
