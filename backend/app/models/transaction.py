from sqlalchemy import String, Date, DateTime, func, ForeignKey, Numeric, Boolean, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.db import Base

class Transaction(Base):
    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), index=True)
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"), nullable=True, index=True)

    type: Mapped[str] = mapped_column(String(10), default="expense")  # expense/income
    amount: Mapped[float] = mapped_column(Numeric(12, 2))
    description: Mapped[str] = mapped_column(String(255), default="")
    date: Mapped[object] = mapped_column(Date, index=True)

    is_recurring: Mapped[bool] = mapped_column(Boolean, default=False)
    recur_every_days: Mapped[int | None] = mapped_column(Integer, nullable=True)  # simple recurrence

    created_at: Mapped[object] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="transactions")
    account = relationship("Account", back_populates="transactions")
    category = relationship("Category", back_populates="transactions")
