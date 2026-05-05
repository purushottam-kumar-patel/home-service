# ServeEase 🏠

A full-stack, Urban Company-style **on-demand home services booking platform** built with Python Flask + SQLite.

## 🚀 Live Demo
Deploy to Render in 1 click — see below.

## ✨ Features

### For Customers
- 🔍 Browse & search services by category and city
- 👨‍🔧 View verified provider profiles with ratings & reviews
- 📅 Real-time booking with date/time selection
- 💰 Price estimator before booking
- 📊 Personal dashboard with booking history
- ⭐ Leave reviews after completed services

### For Providers
- 📋 Accept / Reject incoming booking requests
- ✅ Mark jobs as completed
- 💵 Track earnings dashboard
- 🧑‍💼 Professional profile listing

### For Admins
- 📊 Platform-wide analytics (users, bookings, revenue)
- 👥 Manage all users and providers
- ✅ Verify service providers
- 📋 Monitor all bookings

## 🗂 Project Structure
```
home-services/
├── app.py                  # Flask backend (20+ API routes)
├── requirements.txt
├── Dockerfile
├── render.yaml             # One-click Render deployment
├── run.sh                  # Local startup script
├── templates/
│   ├── index.html          # Landing page
│   ├── dashboard.html      # Customer dashboard
│   ├── provider.html       # Provider dashboard
│   └── admin.html          # Admin panel
└── static/
    ├── style.css           # Full design system
    └── main.js             # Frontend logic
```

## 🔧 Run Locally
```bash
git clone https://github.com/purushottam-kumar-patel/home-services.git
cd home-services
pip install -r requirements.txt
./run.sh
```
Then open **http://localhost:8080**

## 🔑 Demo Accounts
| Role | Email | Password |
|------|-------|----------|
| 👑 Admin | admin@serveease.com | admin123 |
| 👤 Customer | rahul@example.com | pass123 |
| 🔧 Provider | amit@example.com | pass123 |

## 📡 API Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/register` | Register user or provider |
| POST | `/api/login` | Login |
| GET | `/api/services` | List all service categories |
| GET | `/api/providers` | Search providers |
| POST | `/api/book` | Create a booking |
| GET | `/api/my-bookings` | Customer's bookings |
| GET | `/api/provider-bookings` | Provider's incoming requests |
| PATCH | `/api/bookings/<id>/status` | Accept/reject/complete |
| POST | `/api/review` | Submit a review |
| POST | `/api/estimate` | Get price estimate |
| GET | `/api/admin/stats` | Admin dashboard stats |
| PATCH | `/api/admin/providers/<id>/verify` | Verify a provider |

## ☁️ Deploy to Render
1. Push this repo to GitHub
2. Go to [render.com](https://render.com) → New Web Service
3. Connect your GitHub repo
4. Render auto-detects `render.yaml` and deploys!

## 🛠 Tech Stack
- **Backend:** Python Flask
- **Database:** SQLite (auto-created on first run)
- **Frontend:** Vanilla HTML, CSS, JavaScript
- **Deployment:** Docker / Render / Gunicorn
