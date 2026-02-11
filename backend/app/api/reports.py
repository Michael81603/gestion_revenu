from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import select
import io, datetime as dt
import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.graphics.shapes import Drawing, String
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics import renderPDF
from reportlab.pdfgen import canvas

from app.core.db import get_db
from app.api.deps import get_current_user
from app.models import Transaction, Category, Account

router = APIRouter(prefix="/reports", tags=["reports"])

@router.get("/export/csv")
def export_csv(db: Session = Depends(get_db), user=Depends(get_current_user)):
    txs = db.scalars(select(Transaction).where(Transaction.user_id == user.id).order_by(Transaction.date.desc())).all()
    rows = []
    for t in txs:
        rows.append({
            "id": t.id,
            "date": t.date.isoformat(),
            "type": t.type,
            "amount": float(t.amount),
            "description": t.description,
            "account_id": t.account_id,
            "category_id": t.category_id,
            "is_recurring": t.is_recurring,
            "recur_every_days": t.recur_every_days,
        })
    df = pd.DataFrame(rows)
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    data = io.BytesIO(buf.getvalue().encode("utf-8"))
    filename = f"transactions_{dt.date.today().isoformat()}.csv"
    return StreamingResponse(data, media_type="text/csv", headers={"Content-Disposition": f"attachment; filename={filename}"})

@router.get("/export/pdf")
def export_pdf(db: Session = Depends(get_db), user=Depends(get_current_user)):
    txs = db.scalars(select(Transaction).where(Transaction.user_id == user.id).order_by(Transaction.date.desc()).limit(200)).all()

    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    y = height - 50
    c.setFont("Helvetica-Bold", 14)
    c.drawString(40, y, "Gestion de revenu - Rapport (transactions, graphiques)")
    y -= 25
    c.setFont("Helvetica", 9)
    c.drawString(40, y, f"User: {user.username}    Generated: {dt.datetime.now().strftime('%Y-%m-%d %H:%M')}")
    y -= 20

    # Resume
    total_income = sum(float(t.amount) for t in txs if t.type == "income")
    total_expense = sum(float(t.amount) for t in txs if t.type == "expense")
    balance = total_income - total_expense
    c.setFont("Helvetica-Bold", 10)
    c.drawString(40, y, f"Resume: Revenus Ar {total_income:,.2f}   Depenses Ar {total_expense:,.2f}   Solde Ar {balance:,.2f}")
    y -= 18

    # Monthly aggregates (last 6 months)
    today = dt.date.today()
    months = []
    for i in range(5, -1, -1):
        m = (today.replace(day=1) - dt.timedelta(days=30 * i)).replace(day=1)
        months.append(m)
    month_labels = [m.strftime("%b %Y") for m in months]

    def in_month(d, mstart):
        next_m = (mstart.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
        return mstart <= d < next_m

    inc_series = []
    exp_series = []
    for m in months:
        inc = sum(float(t.amount) for t in txs if t.type == "income" and in_month(t.date, m))
        exp = sum(float(t.amount) for t in txs if t.type == "expense" and in_month(t.date, m))
        inc_series.append(inc)
        exp_series.append(exp)

    if y < 260:
        c.showPage()
        y = height - 50
    c.setFont("Helvetica-Bold", 10)
    c.drawString(40, y, "Rapport mensuel (6 derniers mois)")
    y -= 10

    drawing = Drawing(500, 160)
    bc = VerticalBarChart()
    bc.x = 40
    bc.y = 20
    bc.height = 120
    bc.width = 440
    bc.data = [inc_series, exp_series]
    bc.groupSpacing = 10
    bc.barSpacing = 2
    bc.valueAxis.valueMin = 0
    bc.valueAxis.valueMax = max([1.0] + inc_series + exp_series) * 1.1
    bc.valueAxis.valueStep = max(1.0, bc.valueAxis.valueMax / 5)
    bc.categoryAxis.categoryNames = month_labels
    bc.categoryAxis.labels.angle = 30
    bc.categoryAxis.labels.boxAnchor = "ne"
    bc.bars[0].fillColor = colors.HexColor("#22C55E")
    bc.bars[1].fillColor = colors.HexColor("#2563EB")
    drawing.add(bc)
    drawing.add(String(42, 144, "Revenus", fontSize=8, fillColor=colors.HexColor("#22C55E")))
    drawing.add(String(110, 144, "Depenses", fontSize=8, fillColor=colors.HexColor("#2563EB")))
    renderPDF.draw(drawing, c, 40, y - 160)
    y -= 180

    # Yearly aggregates (last 3 years)
    years = [today.year - 2, today.year - 1, today.year]
    inc_year = []
    exp_year = []
    for yr in years:
        inc_year.append(sum(float(t.amount) for t in txs if t.type == "income" and t.date.year == yr))
        exp_year.append(sum(float(t.amount) for t in txs if t.type == "expense" and t.date.year == yr))

    if y < 260:
        c.showPage()
        y = height - 50
    c.setFont("Helvetica-Bold", 10)
    c.drawString(40, y, "Rapport annuel (3 dernieres annees)")
    y -= 10
    drawing2 = Drawing(500, 160)
    bc2 = VerticalBarChart()
    bc2.x = 40
    bc2.y = 20
    bc2.height = 120
    bc2.width = 440
    bc2.data = [inc_year, exp_year]
    bc2.groupSpacing = 10
    bc2.barSpacing = 2
    bc2.valueAxis.valueMin = 0
    bc2.valueAxis.valueMax = max([1.0] + inc_year + exp_year) * 1.1
    bc2.valueAxis.valueStep = max(1.0, bc2.valueAxis.valueMax / 5)
    bc2.categoryAxis.categoryNames = [str(y) for y in years]
    bc2.bars[0].fillColor = colors.HexColor("#22C55E")
    bc2.bars[1].fillColor = colors.HexColor("#2563EB")
    drawing2.add(bc2)
    drawing2.add(String(42, 144, "Revenus", fontSize=8, fillColor=colors.HexColor("#22C55E")))
    drawing2.add(String(110, 144, "Depenses", fontSize=8, fillColor=colors.HexColor("#2563EB")))
    renderPDF.draw(drawing2, c, 40, y - 160)
    y -= 180

    # Period comparisons
    this_month = today.replace(day=1)
    last_month_end = this_month - dt.timedelta(days=1)
    last_month = last_month_end.replace(day=1)
    this_year_start = dt.date(today.year, 1, 1)
    last_year_start = dt.date(today.year - 1, 1, 1)
    last_year_end = dt.date(today.year - 1, 12, 31)

    def period_sum(d1, d2):
        inc = sum(float(t.amount) for t in txs if t.type == "income" and d1 <= t.date <= d2)
        exp = sum(float(t.amount) for t in txs if t.type == "expense" and d1 <= t.date <= d2)
        return inc, exp

    tm_inc, tm_exp = period_sum(this_month, today)
    lm_inc, lm_exp = period_sum(last_month, last_month_end)
    ty_inc, ty_exp = period_sum(this_year_start, today)
    ly_inc, ly_exp = period_sum(last_year_start, last_year_end)

    if y < 120:
        c.showPage()
        y = height - 50
    c.setFont("Helvetica-Bold", 10)
    c.drawString(40, y, "Comparaison de periodes")
    y -= 14
    c.setFont("Helvetica", 9)
    c.drawString(40, y, f"Mois courant vs precedent: Revenus Ar {tm_inc:,.2f} / {lm_inc:,.2f}   Depenses Ar {tm_exp:,.2f} / {lm_exp:,.2f}")
    y -= 12
    c.drawString(40, y, f"Annee courante vs precedente: Revenus Ar {ty_inc:,.2f} / {ly_inc:,.2f}   Depenses Ar {ty_exp:,.2f} / {ly_exp:,.2f}")
    y -= 18

    c.setFont("Helvetica-Bold", 9)
    c.drawString(40, y, "Date")
    c.drawString(110, y, "Type")
    c.drawString(160, y, "Montant (Ar)")
    c.drawString(220, y, "Description")
    y -= 12
    c.setFont("Helvetica", 9)

    for t in txs:
        if y < 60:
            c.showPage()
            y = height - 50
            c.setFont("Helvetica", 9)
        c.drawString(40, y, t.date.isoformat())
        c.drawString(110, y, t.type)
        c.drawRightString(200, y, f"{float(t.amount):.2f} Ar")
        desc = (t.description or "")[:60]
        c.drawString(220, y, desc)
        y -= 12

    c.showPage()
    c.save()

    buffer.seek(0)
    filename = f"transactions_{dt.date.today().isoformat()}.pdf"
    return StreamingResponse(buffer, media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename={filename}"})
