# Expense & Budget Tracker (FastAPI + MySQL + Streamlit + Kivy)

✅ Backend API (FastAPI) + MySQL  
✅ Web dashboard (Streamlit) avec authentification (login/register)  
✅ Mobile (Kivy) : démo simple (login + ajout transaction)

## 0) Pré-requis
- Python 3.10+ (recommandé 3.11)
- MySQL installé et lancé en local
- Un user MySQL `root` **sans mot de passe** (comme demandé)

> Important : certaines installations MySQL refusent root sans mot de passe (sécurité).  
> Si ça bloque, ajoute un mot de passe et modifie `.env`.

## 1) Créer la base MySQL
Connecte-toi à MySQL puis exécute :

```sql
CREATE DATABASE IF NOT EXISTS expense_budget CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

## 2) Lancer le backend (API)
```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/Mac:
# source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env   # Windows
# cp .env.example .env   # Linux/Mac

uvicorn app.main:app --reload
```

Backend: http://localhost:8000  
Docs Swagger: http://localhost:8000/docs

✅ Au 1er lancement, les tables sont créées automatiquement.

## 3) Lancer le web (Streamlit)
Dans un 2ème terminal :

```bash
cd frontend_streamlit
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Web: http://localhost:8501

## 4) Lancer le mobile (Kivy) (optionnel)
```bash
cd mobile_kivy
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Fonctionnalités incluses (MVP solide)
- Auth API (JWT) : register/login
- Transactions : revenus/dépenses + filtres + récurrentes
- Catégories : CRUD
- Budgets par catégorie + alertes dépassement
- Comptes : cash/banque/épargne
- Objectifs épargne : suivi
- Dashboard : graphiques (Plotly) + export CSV + export PDF

## Palette couleurs (moderne)
- Bleu nuit: #0B1220
- Bleu:     #2563EB
- Vert:     #22C55E
- Orange:   #F59E0B
