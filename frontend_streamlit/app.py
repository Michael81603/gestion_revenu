import streamlit as st
import pandas as pd
import plotly.express as px
import datetime as dt

from api_client import API
from ui import inject_css, card

st.set_page_config(page_title="Suivi des depenses et budgets", page_icon=":credit_card:", layout="wide")
inject_css()

API_URL = st.secrets.get("API_URL", "http://localhost:8000")
api = API(API_URL)

# Cache helpers
@st.cache_data(ttl=10)
def cached_get(path, token, params=None):
    return api.get(path, token, params=params)

@st.cache_data(ttl=10)
def cached_download(path, token):
    return api.download(path, token)

if "token" not in st.session_state:
    st.session_state.token = None
if "user" not in st.session_state:
    st.session_state.user = None

# Persist token across refresh using URL query params (simple, no extra deps)
# Support both old and new Streamlit query param APIs for compatibility.
def _load_token_from_url():
    t = None
    try:
        t = st.query_params.get("token")
    except Exception:
        pass

    if not t:
        try:
            qp = st.experimental_get_query_params()
            t = qp.get("token", [None])[0]
        except Exception:
            t = None

    if t and not st.session_state.token:
        st.session_state.token = t


def _save_token_to_url(token):
    if token:
        try:
            st.query_params["token"] = token
        except Exception:
            pass
        try:
            st.experimental_set_query_params(token=token)
        except Exception:
            pass
    else:
        try:
            if "token" in st.query_params:
                del st.query_params["token"]
        except Exception:
            pass
        try:
            st.experimental_set_query_params()
        except Exception:
            pass

_load_token_from_url()

def auth_view():
    st.title("Suivi des depenses et budgets")
    st.caption("Connectez-vous pour consulter votre compte, transactions et solde actuel.")

    tab1, tab2 = st.tabs(["Se connecter", "Creer un compte"])

    with tab1:
        with st.form("login_form"):
            username = st.text_input("Nom d'utilisateur")
            password = st.text_input("Mot de passe", type="password")
            ok = st.form_submit_button("Connexion")
        if ok:
            try:
                data = api.login(username, password)
                st.session_state.token = data["access_token"]
                _save_token_to_url(st.session_state.token)
                st.success("Connecte.")
                st.rerun()
            except Exception as e:
                st.error("Identifiants incorrects ou API non disponible.")

    with tab2:
        with st.form("register_form"):
            username = st.text_input("Nom d'utilisateur", key="r_user")
            email = st.text_input("Email", key="r_email")
            password = st.text_input("Mot de passe (min 6)", type="password", key="r_pass")
            ok = st.form_submit_button("Creer mon compte")
        if ok:
            try:
                api.register(username, email, password)
                st.success("Compte cree. Tu peux te connecter.")
            except Exception:
                st.error("Impossible de creer le compte (nom d'utilisateur/email deja pris ?)")

def main_view():
    token = st.session_state.token
    st.sidebar.title("Menu")
    if st.sidebar.button("Deconnexion"):
        st.session_state.token = None
        _save_token_to_url(None)
        st.rerun()

    page = st.sidebar.radio("Pages", ["Tableau de bord", "Transactions", "Budgets", "Categories", "Comptes", "Objectifs", "Exports"])

    # Load base data (cached)
    accounts = cached_get("/accounts", token)
    categories = cached_get("/categories", token)
    txs = cached_get("/transactions", token)

    df = pd.DataFrame(txs)
    if not df.empty:
        df["date"] = pd.to_datetime(df["date"])
        df["amount"] = df["amount"].astype(float)

    colA, colB, colC, colD = st.columns(4)
    total_income = float(df.loc[df["type"]=="income", "amount"].sum()) if not df.empty else 0
    total_expense = float(df.loc[df["type"]=="expense", "amount"].sum()) if not df.empty else 0
    net = total_income - total_expense
    colA.metric("Revenus", f"Ar {total_income:,.2f}")
    colB.metric("Depenses", f"Ar {total_expense:,.2f}")
    colC.metric("Solde net", f"Ar {net:,.2f}")
    colD.metric("Transactions", f"{len(df)}")

    if page == "Tableau de bord":
        st.subheader("Tableau de bord financier")
        card("Alertes budget", "Depassement par categorie (mois en cours)", pills=[("OK/Alerte auto", "k-warn")])

        month = dt.date.today().replace(day=1)
        try:
            status = cached_get("/budgets/status", token, params={"month": month.isoformat()})
            sdf = pd.DataFrame(status)
        except Exception:
            sdf = pd.DataFrame()

        if not sdf.empty:
            sdf["exceeded"] = sdf["exceeded"].astype(bool)
            id_to_name = {c["id"]: c["name"] for c in categories}
            sdf["category"] = sdf["category_id"].map(id_to_name).fillna("Categorie inconnue")
            sdf["limit_amount"] = sdf["limit_amount"].astype(float)
            sdf["spent_amount"] = sdf["spent_amount"].astype(float)
            sdf["remaining"] = (sdf["limit_amount"] - sdf["spent_amount"]).round(2)
            sdf["exceed_amount"] = (sdf["spent_amount"] - sdf["limit_amount"]).clip(lower=0).round(2)
            sdf["usage_ratio"] = sdf["spent_amount"] / sdf["limit_amount"]
            sdf["usage_ratio"] = sdf["usage_ratio"].replace([float("inf"), float("-inf")], 0).fillna(0)
            sdf["usage_pct"] = (sdf["usage_ratio"] * 100).round(1)
            sdf["exceed_pct"] = ((sdf["usage_ratio"] - 1) * 100).clip(lower=0).round(1)

            exceeded = sdf[sdf["exceeded"] == True].sort_values("exceed_amount", ascending=False)
            warn = sdf[(sdf["exceeded"] == False) & (sdf["usage_ratio"] >= 0.8)].sort_values("usage_ratio", ascending=False)

            if not exceeded.empty:
                total_over = float(exceeded["exceed_amount"].sum())
                st.error(f"{len(exceeded)} budget(s) depasse(s) ce mois. Depassement total: Ar {total_over:,.2f}")
                for _, row in exceeded.iterrows():
                    cols = st.columns([2, 1, 1])
                    cols[0].markdown(f"**{row['category']}**")
                    cols[1].metric("Depense", f"Ar {row['spent_amount']:,.2f}")
                    cols[2].metric("Limite", f"Ar {row['limit_amount']:,.2f}")
                    st.progress(min(row["usage_ratio"], 1.0))
                    st.caption(
                        f"Depassement: Ar {row['exceed_amount']:,.2f} (+{row['exceed_pct']:.1f}%)"
                    )
            else:
                st.success("Aucun budget depasse.")

            if not warn.empty:
                st.warning("Budgets proches de la limite (>= 80%).")
                for _, row in warn.iterrows():
                    cols = st.columns([2, 1, 1])
                    cols[0].markdown(f"**{row['category']}**")
                    cols[1].metric("Depense", f"Ar {row['spent_amount']:,.2f}")
                    cols[2].metric("Limite", f"Ar {row['limit_amount']:,.2f}")
                    st.progress(min(row["usage_ratio"], 1.0))
                    st.caption(
                        f"Utilisation: {row['usage_pct']:.1f}% | Reste: Ar {row['remaining']:,.2f}"
                    )
        else:
            st.info("Ajoutez des budgets pour voir les alertes.")

        if not df.empty:
            # By category
            cat_map = {c["id"]: c["name"] for c in categories}
            df["category"] = df["category_id"].map(cat_map).fillna("Sans categorie")
            exp = df[df["type"]=="expense"].copy()
            if not exp.empty:
                fig1 = px.pie(exp, names="category", values="amount", title="Depenses par categorie")
                st.plotly_chart(fig1, use_container_width=True)

            # By time
            daily = df.groupby([pd.Grouper(key="date", freq="D"), "type"])["amount"].sum().reset_index()
            fig2 = px.line(daily, x="date", y="amount", color="type", title="Evolution par jour")
            st.plotly_chart(fig2, use_container_width=True)

            st.divider()
            st.subheader("Rapports mensuels et annuels")

            df["month"] = df["date"].dt.to_period("M").dt.to_timestamp()
            df["year"] = df["date"].dt.year

            month_summary = (
                df.groupby(["month", "type"])["amount"]
                .sum()
                .reset_index()
            )
            fig_m = px.bar(
                month_summary,
                x="month",
                y="amount",
                color="type",
                barmode="group",
                title="Rapport mensuel (revenus vs depenses)",
            )
            st.plotly_chart(fig_m, use_container_width=True)

            year_summary = (
                df.groupby(["year", "type"])["amount"]
                .sum()
                .reset_index()
            )
            fig_y = px.bar(
                year_summary,
                x="year",
                y="amount",
                color="type",
                barmode="group",
                title="Rapport annuel (revenus vs depenses)",
            )
            st.plotly_chart(fig_y, use_container_width=True)

            st.divider()
            st.subheader("Comparaisons de periodes")

            today = dt.date.today()
            this_month_start = dt.date(today.year, today.month, 1)
            last_month_end = this_month_start - dt.timedelta(days=1)
            last_month_start = dt.date(last_month_end.year, last_month_end.month, 1)

            this_year_start = dt.date(today.year, 1, 1)
            last_year_start = dt.date(today.year - 1, 1, 1)
            last_year_end = dt.date(today.year - 1, 12, 31)

            def period_sum(d1, d2):
                mask = (df["date"].dt.date >= d1) & (df["date"].dt.date <= d2)
                income = float(df.loc[mask & (df["type"]=="income"), "amount"].sum())
                expense = float(df.loc[mask & (df["type"]=="expense"), "amount"].sum())
                return income, expense

            tm_inc, tm_exp = period_sum(this_month_start, today)
            lm_inc, lm_exp = period_sum(last_month_start, last_month_end)

            ty_inc, ty_exp = period_sum(this_year_start, today)
            ly_inc, ly_exp = period_sum(last_year_start, last_year_end)

            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**Mois courant vs mois precedent**")
                st.metric("Revenus (Ar)", f"{tm_inc:,.2f}", delta=f"{tm_inc - lm_inc:,.2f}")
                st.metric("Depenses (Ar)", f"{tm_exp:,.2f}", delta=f"{tm_exp - lm_exp:,.2f}")
            with col2:
                st.markdown("**Annee courante vs annee precedente**")
                st.metric("Revenus (Ar)", f"{ty_inc:,.2f}", delta=f"{ty_inc - ly_inc:,.2f}")
                st.metric("Depenses (Ar)", f"{ty_exp:,.2f}", delta=f"{ty_exp - ly_exp:,.2f}")
        else:
            st.info("Aucune transaction. Ajoutez-en dans l'onglet Transactions.")

    elif page == "Transactions":
        st.subheader("Transactions")

        with st.expander("Ajouter une transaction", expanded=True):
            a_names = {a["name"]: a["id"] for a in accounts}
            c1, c2, c3, c4 = st.columns(4)
            acc_name = c1.selectbox("Compte", list(a_names.keys()) if a_names else ["Creer un compte d'abord"])
            tx_type_label = c2.selectbox("Type", ["Depense", "Revenu"])
            tx_type = "expense" if tx_type_label == "Depense" else "income"
            amount = c3.number_input("Montant (Ar)", min_value=0.0, step=1.0)
            date = c4.date_input("Date", value=dt.date.today())
            desc = st.text_input("Description", value="")

            filtered = [c for c in categories if c["type"] == tx_type]
            c_names = {"(Sans categorie)": None, **{c["name"]: c["id"] for c in filtered}}
            cat_name = st.selectbox("Categorie", list(c_names.keys()))
            rec = st.checkbox("Recurrente ?")
            every = st.number_input("Tous les X jours", min_value=1, step=1, value=30) if rec else None

            if st.button("Ajouter"):
                if not accounts:
                    st.error("Creez un compte avant.")
                elif amount <= 0:
                    st.error("Montant invalide.")
                else:
                    payload = {
                        "account_id": a_names.get(acc_name),
                        "category_id": c_names.get(cat_name),
                        "type": tx_type,
                        "amount": float(amount),
                        "description": desc,
                        "date": date.isoformat(),
                        "is_recurring": rec,
                        "recur_every_days": int(every) if rec else None
                    }
                    try:
                        api.post("/transactions", token, json=payload)
                        st.success("Transaction ajoutee.")
                        st.rerun()
                    except Exception:
                        st.error("Erreur lors de l'ajout. Verifiez l'API.")

        st.divider()
        if not df.empty:
            st.dataframe(df.sort_values("date", ascending=False), use_container_width=True, hide_index=True)
        else:
            st.info("Aucune transaction.")

    elif page == "Budgets":
        st.subheader("Budgets par categorie")

        c_names = {c["name"]: c for c in categories if c["type"]=="expense"}
        if not c_names:
            st.info("Creez d'abord des categories (type depense).")
        else:
            with st.form("budget_form"):
                cat = st.selectbox("Categorie", list(c_names.keys()))
                month = st.date_input("Mois (choisir un jour du mois)", value=dt.date.today().replace(day=1))
                limit_amount = st.number_input("Budget (limite)", min_value=1.0, step=10.0, value=500.0, format="%.2f")
                ok = st.form_submit_button("Enregistrer")
            if ok:
                try:
                    api.post("/budgets", token, json={"category_id": c_names[cat]["id"], "month": month.isoformat(), "limit_amount": float(limit_amount)})
                    st.success("Budget enregistre.")
                except Exception:
                    st.error("Erreur budget.")

            try:
                status = api.get("/budgets/status", token, params={"month": month.isoformat()})
                sdf = pd.DataFrame(status)
            except Exception:
                sdf = pd.DataFrame()

            if not sdf.empty:
                # Show names
                id_to_name = {c["id"]: c["name"] for c in categories}
                sdf["category"] = sdf["category_id"].map(id_to_name)
                st.dataframe(sdf[["category","limit_amount","spent_amount","remaining","exceeded"]], use_container_width=True, hide_index=True)
            else:
                st.info("Aucun budget pour ce mois.")

    elif page == "Categories":
        st.subheader("Categories")
        with st.form("cat_form"):
            name = st.text_input("Nom")
            type_label = st.selectbox("Type", ["Depense", "Revenu"])
            type_ = "expense" if type_label == "Depense" else "income"
            color = st.color_picker("Couleur", value="#2563EB")
            ok = st.form_submit_button("Creer")
        if ok:
            try:
                api.post("/categories", token, json={"name": name, "type": type_, "color": color})
                st.success("Categorie ajoutee.")
                st.rerun()
            except Exception:
                st.error("Erreur lors de la creation de categorie.")

        st.divider()
        st.subheader("Supprimer des categories")
        if categories:
            cat_map = {c["name"]: c["id"] for c in categories}
            cat_to_delete = st.multiselect("Categories a supprimer", list(cat_map.keys()))
            if st.button("Supprimer les categories"):
                if not cat_to_delete:
                    st.info("Selectionne au moins une categorie.")
                else:
                    try:
                        for name in cat_to_delete:
                            api.delete(f"/categories/{cat_map[name]}", token)
                        st.success("Categories supprimees.")
                        st.rerun()
                    except Exception:
                        st.error("Erreur lors de la suppression.")
        else:
            st.info("Aucune categorie a supprimer.")

        st.divider()
        st.dataframe(pd.DataFrame(categories), use_container_width=True, hide_index=True)

    elif page == "Comptes":
        st.subheader("Comptes")
        with st.form("acc_form"):
            name = st.text_input("Nom du compte")
            kind_label = st.selectbox("Type", ["Especes", "Banque", "Epargne"])
            kind = {"Especes": "cash", "Banque": "bank", "Epargne": "savings"}[kind_label]
            balance = st.number_input("Solde initial (Ar)", value=0.0, step=10.0)
            ok = st.form_submit_button("Creer")
        if ok:
            try:
                api.post("/accounts", token, json={"name": name, "kind": kind, "balance": float(balance)})
                st.success("Compte cree.")
                st.rerun()
            except Exception:
                st.error("Erreur lors de la creation du compte.")

        st.divider()
        st.dataframe(pd.DataFrame(accounts), use_container_width=True, hide_index=True)

    elif page == "Objectifs":
        st.subheader("Objectifs d'epargne")
        goals = api.get("/goals", token)
        with st.form("goal_form"):
            name = st.text_input("Nom objectif")
            target = st.number_input("Objectif (Ar)", min_value=1.0, step=10.0, value=1000.0)
            current = st.number_input("Deja epargne (Ar)", min_value=0.0, step=10.0, value=0.0)
            date = st.date_input("Date cible (optionnel)", value=None)
            ok = st.form_submit_button("Creer")
        if ok:
            try:
                api.post("/goals", token, json={"name": name, "target_amount": float(target), "current_amount": float(current), "target_date": date.isoformat() if date else None})
                st.success("Objectif cree.")
                st.rerun()
            except Exception:
                st.error("Erreur objectif.")

        if goals:
            gdf = pd.DataFrame(goals)
            gdf["progress"] = (gdf["current_amount"].astype(float) / gdf["target_amount"].astype(float) * 100).round(1)
            st.dataframe(gdf, use_container_width=True, hide_index=True)
        else:
            st.info("Aucun objectif.")

    elif page == "Exports":
        st.subheader("Exports")
        col1, col2 = st.columns(2)
        if col1.button("Telecharger CSV"):
            content, ctype = cached_download("/reports/export/csv", token)
            st.download_button("Cliquez ici pour enregistrer", data=content, file_name="transactions.csv", mime=ctype)
        if col2.button("Telecharger PDF"):
            content, ctype = cached_download("/reports/export/pdf", token)
            st.download_button("Cliquez ici pour enregistrer", data=content, file_name="transactions.pdf", mime=ctype)

if st.session_state.token:
    try:
        main_view()
    except Exception:
        st.error("API indisponible. Lance le backend sur http://localhost:8000")
else:
    auth_view()
