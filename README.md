# Ticket Management System

A backend application built with FastAPI to manage support tickets. Users can create, update, and track tickets through REST APIs.

---

## 👨‍💻 My Contribution

* Built backend using FastAPI
* Implemented JWT-based authentication
* Developed ticket CRUD APIs
* Structured project into routers, services, models, and schemas
* Integrated SQLite using SQLAlchemy
* Added basic testing with pytest

---

## ✨ Features

* User authentication (login/register)
* Create, update, delete, and view tickets
* Ticket status tracking (Open / In Progress / Closed)
* Basic admin functionality

---

## 🛠️ Tech Stack

* FastAPI (Python)
* SQLite + SQLAlchemy
* JWT Authentication
* Pytest

---

## ⚙️ Run Locally

```bash
git clone https://github.com/your-priyanshuxsrivastava/ticket-management-system.git
cd ticket-management-system
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

---

## 🌐 API Docs

Open: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

## 🧪 Run Tests

```bash
pytest -v
```

---
