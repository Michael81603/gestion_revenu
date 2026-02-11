import datetime as dt
import os

import requests
from kivy.app import App
from kivy.lang import Builder
from kivy.properties import DictProperty, ListProperty, NumericProperty, StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen, ScreenManager
from kivy.core.window import Window

# =========================
# Matplotlib + Kivy canvas (ROBUSTE)
# =========================
try:
    import matplotlib
    matplotlib.use("Agg")  # backend stable (Windows/Python 3.12)
    import matplotlib.pyplot as plt

    FigureCanvasKivyAgg = None

    # 1) Garden (install via: garden install matplotlib)
    try:
        from kivy.garden.matplotlib.backend_kivyagg import FigureCanvasKivyAgg  # type: ignore
    except Exception:
        pass

    # 2) pip package (kivy-garden.matplotlib dev0)
    if FigureCanvasKivyAgg is None:
        try:
            from kivy_garden.matplotlib.backend_kivyagg import FigureCanvasKivyAgg  # type: ignore
        except Exception:
            pass

except Exception as e:
    FigureCanvasKivyAgg = None
    plt = None
    print("Matplotlib/Garden import error:", e)

# =========================
# Plyer notifications
# =========================
try:
    from plyer import notification
except Exception:
    notification = None

API_URL = os.environ.get("API_URL", "http://localhost:8000")


class BudgetBar(BoxLayout):
    percent = NumericProperty(0.0)
    bar_color = ListProperty([0.13, 0.78, 0.36, 1])


class BudgetRow(BoxLayout):
    title = StringProperty("")
    spent_text = StringProperty("0")
    limit_text = StringProperty("0")
    percent = NumericProperty(0.0)
    bar_color = ListProperty([0.13, 0.78, 0.36, 1])


class ChartCard(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._chart_widget = None

    def set_chart(self, fig):
        self.clear_widgets()
        if FigureCanvasKivyAgg is None or fig is None:
            self.add_widget(
                Label(
                    text="Graph indisponible (matplotlib/garden).",
                    color=(0.35, 0.4, 0.5, 1),
                )
            )
            return
        self._chart_widget = FigureCanvasKivyAgg(fig)
        self.add_widget(self._chart_widget)


class NotificationRow(BoxLayout):
    icon_text = StringProperty("!")
    icon_bg = ListProperty([0.88, 0.26, 0.26, 1])
    title = StringProperty("Alerte")
    body = StringProperty("Message")
    time_text = StringProperty("maintenant")


class LoginScreen(Screen):
    message = StringProperty("")

    def do_login(self, username, password):
        app = App.get_running_app()
        ok, msg = app.login(username, password)
        if not ok:
            self.message = msg
            return
        self.message = ""
        app.root.current = "main"


class MainScreen(Screen):
    pass


class RootManager(ScreenManager):
    pass


class ExpenseApp(App):
    total_balance = NumericProperty(0.0)
    total_income = NumericProperty(0.0)
    total_expense = NumericProperty(0.0)
    alert_text = StringProperty("Connecte-toi pour charger tes donnees.")
    alert_messages = ListProperty([])
    alert_items = ListProperty([])

    categories = ListProperty([])
    category_map = DictProperty({})
    budgets = DictProperty({})
    budget_list = ListProperty([])
    transactions = ListProperty([])
    accounts = ListProperty([])
    account_names = ListProperty([])
    account_map = DictProperty({})
    default_account_id = NumericProperty(0)
    token = StringProperty("")

    def build(self):
        try:
            Window.size = (420, 820)
        except Exception:
            pass
        return Builder.load_file("main.kv")

    # -------------------------
    # Auth + Sync
    # -------------------------
    def login(self, username, password):
        try:
            r = requests.post(
                f"{API_URL}/auth/login",
                data={"username": username, "password": password},
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                timeout=10,
            )
        except Exception:
            return False, "API non disponible"
        if r.status_code != 200:
            return False, "Identifiants incorrects"
        self.token = r.json().get("access_token", "")
        if not self.token:
            return False, "Token manquant"

        ok, msg = self._sync_all()
        if not ok:
            return False, msg
        return True, ""

    def _headers(self):
        return {"Authorization": f"Bearer {self.token}"} if self.token else {}

    def _sync_all(self):
        ok, msg = self._ensure_defaults()
        if not ok:
            return False, msg
        ok, msg = self._load_transactions()
        if not ok:
            return False, msg
        ok, msg = self._load_budget_status()
        if not ok:
            return False, msg
        self._check_alerts()
        self._refresh_all()
        return True, ""

    def _ensure_defaults(self):
        ok, data = self._get("/accounts")
        if not ok:
            return False, data
        self.accounts = data
        if not self.accounts:
            ok, acc = self._post("/accounts", {"name": "Cash", "kind": "cash", "balance": 0})
            if not ok:
                return False, acc
            self.accounts = [acc]
        self.default_account_id = self.accounts[0]["id"]
        self.account_names = [a.get("name", "Compte") for a in self.accounts]
        self.account_map = {a.get("name", f"Compte {a.get('id')}"): a.get("id") for a in self.accounts}

        ok, data = self._get("/categories")
        if not ok:
            return False, data
        expense_cats = [c for c in data if c["type"] == "expense"]
        expense_cats.sort(key=lambda c: c["name"])
        self.categories = [c["name"] for c in expense_cats]
        self.category_map = {c["name"]: c["id"] for c in expense_cats}
        return True, ""

    def _load_transactions(self):
        today = dt.date.today()
        date_from = (today - dt.timedelta(days=180)).isoformat()
        ok, data = self._get("/transactions", params={"date_from": date_from, "date_to": today.isoformat()})
        if not ok:
            return False, data
        self.transactions = data
        return True, ""

    def _load_budget_status(self):
        month = dt.date.today().replace(day=1).isoformat()
        ok, data = self._get("/budgets/status", params={"month": month})
        if not ok:
            return False, data
        self.budget_list = data
        self.budgets = {b["category_id"]: b for b in data}
        return True, ""

    # -------------------------
    # Actions UI
    # -------------------------
    def add_transaction(self, amount_text, category, tx_type, account_name=None):
        try:
            amount = float(amount_text.replace("Ar", "").strip())
        except Exception:
            self._set_alert("Montant invalide.")
            return
        if amount <= 0:
            self._set_alert("Montant invalide.")
            return

        account_id = self.default_account_id
        if account_name:
            account_id = self.account_map.get(account_name, self.default_account_id)

        category_id = None if tx_type == "income" else self.category_map.get(category)
        payload = {
            "account_id": int(account_id),
            "category_id": category_id,
            "type": tx_type,
            "amount": float(amount),
            "description": "",
            "date": dt.date.today().isoformat(),
            "is_recurring": False,
            "recur_every_days": None,
        }
        ok, data = self._post("/transactions", payload)
        if not ok:
            self._set_alert(data)
            return
        self._sync_all()

    def add_budget(self, category, amount_text):
        try:
            amount = float(amount_text.replace("Ar", "").strip())
        except Exception:
            self._set_alert("Montant de budget invalide.")
            return
        if amount <= 0:
            self._set_alert("Montant de budget invalide.")
            return

        cat_id = self.category_map.get(category)
        if not cat_id:
            self._set_alert("Categorie invalide.")
            return

        month = dt.date.today().replace(day=1).isoformat()
        payload = {"category_id": int(cat_id), "month": month, "limit_amount": float(amount)}
        ok, data = self._post("/budgets", payload)
        if not ok:
            self._set_alert(data)
            return
        self._sync_all()

    def _refresh_all(self):
        self._compute_totals()
        main = self.root.get_screen("main")
        self._refresh_budgets(main)
        self._refresh_chart(main)
        self._refresh_notifications(main)

    def _compute_totals(self):
        income = 0.0
        expense = 0.0
        for tx in self.transactions:
            if tx["type"] == "income":
                income += tx["amount"]
            else:
                expense += tx["amount"]
        self.total_income = income
        self.total_expense = expense
        self.total_balance = sum([a.get("balance", 0) for a in self.accounts]) if self.accounts else 0.0

    def _refresh_budgets(self, main):
        id_to_name = {v: k for k, v in self.category_map.items()}
        container = main.ids.get("budget_list")
        if container is None:
            return
        container.clear_widgets()

        for status in self.budget_list:
            cat_name = id_to_name.get(status.get("category_id"), "Categorie")
            limit = float(status.get("limit_amount", 0))
            spent = float(status.get("spent_amount", 0))
            percent = 0.0 if limit == 0 else min(spent / limit, 1.5)
            over = spent > limit

            row = BudgetRow()
            row.title = f"Budget {cat_name}"
            row.spent_text = f"Ar {spent:.0f}"
            row.limit_text = f"Ar {limit:.0f}"
            row.percent = percent
            row.bar_color = [0.88, 0.26, 0.26, 1] if over else [0.13, 0.78, 0.36, 1]
            container.add_widget(row)

        if not self.budget_list:
            row = BudgetRow()
            row.title = "Aucun budget"
            row.spent_text = "Ar 0"
            row.limit_text = "Ar 0"
            row.percent = 0.0
            row.bar_color = [0.13, 0.78, 0.36, 1]
            container.add_widget(row)

    def _refresh_chart(self, main):
        # message clair si garden/plt pas charge
        if plt is None or FigureCanvasKivyAgg is None:
            main.ids.chart_card.set_chart(None)
            self._set_alert("Graph indisponible: matplotlib/garden non charge.")
            return

        months = self._last_six_months()
        income_series = [0.0] * len(months)
        expense_series = [0.0] * len(months)

        for tx in self.transactions:
            date = self._parse_date(tx["date"])
            key = date.strftime("%b")
            if key in months:
                idx = months.index(key)
                if tx["type"] == "income":
                    income_series[idx] += float(tx["amount"])
                else:
                    expense_series[idx] += float(tx["amount"])

        fig = plt.figure(figsize=(4.6, 2.6), dpi=100)
        ax = fig.add_subplot(111)

        ax.plot(months, income_series, color="#23c25b", marker="o", linewidth=2.4)
        ax.bar(months, expense_series, color="#1f6ad4", alpha=0.85)

        ax.set_title("Revenus vs Depenses", fontsize=10)
        ax.grid(axis="y", alpha=0.25)
        ax.set_facecolor("#ffffff")
        fig.tight_layout()

        main.ids.chart_card.set_chart(fig)

    def _last_six_months(self):
        now = dt.date.today()
        months = []
        for i in range(5, -1, -1):
            month = (now.replace(day=1) - dt.timedelta(days=30 * i)).strftime("%b")
            if month not in months:
                months.append(month)
        return months

    # -------------------------
    # Alerts
    # -------------------------
    def _check_alerts(self):
        items = []
        id_to_name = {v: k for k, v in self.category_map.items()}
        for status in self.budget_list:
            try:
                limit = float(status.get("limit_amount", 0))
                spent = float(status.get("spent_amount", 0))
            except Exception:
                limit = 0.0
                spent = 0.0
            exceeded = status.get("exceeded")
            if exceeded is None:
                exceeded = spent > limit
            if bool(exceeded):
                cat_name = id_to_name.get(status.get("category_id"), "categorie")
                items.append(
                    {
                        "kind": "budget",
                        "title": "Budget depasse",
                        "body": f"Categorie: {cat_name}",
                        "time_text": "maintenant",
                        "priority": 1,
                    }
                )
        if self.total_balance < 10000:
            items.append(
                {
                    "kind": "balance",
                    "title": "Solde faible",
                    "body": "Sous Ar 10000",
                    "time_text": "maintenant",
                    "priority": 2,
                }
            )

        if not items:
            items = [
                {
                    "kind": "info",
                    "title": "Aucune alerte",
                    "body": "Tout est ok",
                    "time_text": "maintenant",
                    "priority": 3,
                }
            ]

        items.sort(key=lambda x: x.get("priority", 99))
        self.alert_items = items
        self.alert_messages = [f"{i['title']}: {i['body']}" for i in items]
        self.alert_text = self.alert_messages[0]

        # Notify only on critical cases (first message)
        if items and items[0].get("kind") != "info":
            self._notify(f"{items[0]['title']}: {items[0]['body']}")

    def _notify(self, message):
        if notification is None:
            return
        try:
            notification.notify(title="Gestion de revenu", message=message, timeout=3)
        except Exception:
            pass

    def _set_alert(self, message):
        self.alert_text = message

    def _refresh_notifications(self, main):
        box = main.ids.get("notification_list")
        if box is None:
            return
        box.clear_widgets()
        for item in self.alert_items:
            row = NotificationRow()
            kind = item.get("kind")
            if kind == "budget":
                row.icon_text = "!"
                row.icon_bg = [0.88, 0.26, 0.26, 1]
            elif kind == "balance":
                row.icon_text = "!"
                row.icon_bg = [0.95, 0.67, 0.15, 1]
            else:
                row.icon_text = "i"
                row.icon_bg = [0.13, 0.78, 0.36, 1]
            row.title = item.get("title", "Alerte")
            row.body = item.get("body", "")
            row.time_text = item.get("time_text", "maintenant")
            box.add_widget(row)

    # -------------------------
    # HTTP
    # -------------------------
    def _get(self, path, params=None):
        try:
            r = requests.get(f"{API_URL}{path}", headers=self._headers(), params=params, timeout=10)
        except Exception:
            return False, "API non disponible"
        if r.status_code != 200:
            return False, f"Erreur API: {r.text}"
        return True, r.json()

    def _post(self, path, payload):
        try:
            r = requests.post(f"{API_URL}{path}", headers=self._headers(), json=payload, timeout=10)
        except Exception:
            return False, "API non disponible"
        if r.status_code != 200:
            return False, f"Erreur API: {r.text}"
        return True, r.json()

    def _parse_date(self, value):
        if isinstance(value, dt.date):
            return value
        return dt.date.fromisoformat(value)


if __name__ == "__main__":
    ExpenseApp().run()
