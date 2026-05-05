from flask import Flask, render_template, request, jsonify, session
import sqlite3, hashlib, os
from datetime import datetime

app = Flask(__name__)
# Use a fixed secret key — never regenerate randomly or sessions break on restart
app.secret_key = os.environ.get('SECRET_KEY', 'serveease-super-secret-key-2026-do-not-change')
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = False  # Set True when using HTTPS
DB_PATH = "serveease.db"

# ─── DB INIT ────────────────────────────────────────────────────────────────
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.executescript('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
            phone TEXT DEFAULT '', password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'user',
            location TEXT DEFAULT '', created_at TEXT NOT NULL);

        CREATE TABLE IF NOT EXISTS providers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL, category TEXT NOT NULL,
            bio TEXT DEFAULT '', hourly_rate REAL DEFAULT 0,
            experience TEXT DEFAULT '', verified INTEGER DEFAULT 0,
            avg_rating REAL DEFAULT 0, total_reviews INTEGER DEFAULT 0,
            total_earnings REAL DEFAULT 0,
            FOREIGN KEY(user_id) REFERENCES users(id));

        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL, provider_id INTEGER NOT NULL,
            service TEXT NOT NULL, address TEXT NOT NULL,
            date TEXT NOT NULL, time TEXT NOT NULL,
            price REAL DEFAULT 0, status TEXT DEFAULT 'pending',
            notes TEXT DEFAULT '', created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(provider_id) REFERENCES providers(id));

        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            booking_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
            provider_id INTEGER NOT NULL, rating INTEGER NOT NULL,
            comment TEXT NOT NULL, created_at TEXT NOT NULL,
            FOREIGN KEY(booking_id) REFERENCES bookings(id));

        CREATE TABLE IF NOT EXISTS contacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT, email TEXT, message TEXT, created_at TEXT);
    ''')
    conn.commit()
    # Seed demo data if empty
    if not c.execute('SELECT 1 FROM users').fetchone():
        _seed(conn, c)
    conn.close()

def _seed(conn, c):
    now = datetime.now().isoformat()
    h = lambda p: hashlib.sha256(p.encode()).hexdigest()
    # Admin
    c.execute("INSERT INTO users VALUES(NULL,'Admin','admin@serveease.com','9000000000',?,'admin','Mumbai',?)",(h('admin123'),now))
    # Sample users
    c.execute("INSERT INTO users VALUES(NULL,'Rahul Sharma','rahul@example.com','9876543210',?,'user','Delhi',?)",(h('pass123'),now))
    c.execute("INSERT INTO users VALUES(NULL,'Priya Patel','priya@example.com','9123456789',?,'user','Mumbai',?)",(h('pass123'),now))
    # Sample providers
    c.execute("INSERT INTO users VALUES(NULL,'Amit Kumar','amit@example.com','9988776655',?,'provider','Delhi',?)",(h('pass123'),now))
    c.execute("INSERT INTO users VALUES(NULL,'Sunita Singh','sunita@example.com','9877665544',?,'provider','Mumbai',?)",(h('pass123'),now))
    c.execute("INSERT INTO users VALUES(NULL,'Raj Verma','raj@example.com','9766554433',?,'provider','Bangalore',?)",(h('pass123'),now))
    c.execute("INSERT INTO users VALUES(NULL,'Meena Das','meena@example.com','9655443322',?,'provider','Delhi',?)",(h('pass123'),now))
    conn.commit()
    c.execute("INSERT INTO providers VALUES(NULL,4,'Plumbing','Expert plumber with 10 years experience in residential & commercial projects.',450,'10 years',1,4.8,23,41400)")
    c.execute("INSERT INTO providers VALUES(NULL,5,'Cleaning','Deep cleaning specialist. Eco-friendly products used.',350,'7 years',1,4.9,41,57050)")
    c.execute("INSERT INTO providers VALUES(NULL,6,'Electrical','Certified electrician for wiring, fuse boxes, and appliance installation.',500,'12 years',1,4.7,18,36000)")
    c.execute("INSERT INTO providers VALUES(NULL,7,'Furniture Repair','Furniture restoration and carpentry expert.',400,'8 years',0,4.6,12,19200)")
    conn.commit()
    # Sample bookings & reviews
    c.execute("INSERT INTO bookings VALUES(NULL,2,1,'Plumbing','12 MG Road, Delhi','2026-05-01','10:00',450,'completed','Fix kitchen sink leakage',?)",(now,))
    c.execute("INSERT INTO bookings VALUES(NULL,3,2,'Cleaning','8 Juhu Beach Road, Mumbai','2026-05-03','09:00',700,'completed','Full home deep clean',?)",(now,))
    c.execute("INSERT INTO bookings VALUES(NULL,2,1,'Plumbing','12 MG Road, Delhi','2026-05-10','11:00',450,'pending','Bathroom pipe repair',?)",(now,))
    conn.commit()
    c.execute("INSERT INTO reviews VALUES(NULL,1,2,1,5,'Amit was amazing! Fixed everything quickly and cleanly.',?)",(now,))
    c.execute("INSERT INTO reviews VALUES(NULL,2,3,2,5,'Sunita did a perfect job. House smells fresh!',?)",(now,))
    conn.commit()

init_db()

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def hp(p): return hashlib.sha256(p.encode()).hexdigest()
def current_user(): return session.get('user_id')

# ─── PAGES ──────────────────────────────────────────────────────────────────
@app.route('/') 
def index(): return render_template('index.html')

@app.route('/dashboard')
def dashboard(): return render_template('dashboard.html')

@app.route('/provider-dashboard')
def provider_dashboard(): return render_template('provider.html')

@app.route('/admin')
def admin(): return render_template('admin.html')

# ─── AUTH ────────────────────────────────────────────────────────────────────
@app.route('/api/register', methods=['POST'])
def register():
    d = request.json
    name=d.get('name','').strip(); email=d.get('email','').strip()
    phone=d.get('phone','').strip(); password=d.get('password','').strip()
    role=d.get('role','user'); location=d.get('location','').strip()
    category=d.get('category',''); hourly_rate=d.get('hourly_rate',0); bio=d.get('bio','')
    if not name or not email or not password:
        return jsonify({"status":"error","message":"Name, email and password are required."}), 400
    if len(password) < 6:
        return jsonify({"status":"error","message":"Password must be at least 6 characters."}), 400
    conn = get_db()
    try:
        cur = conn.execute('INSERT INTO users(name,email,phone,password_hash,role,location,created_at) VALUES(?,?,?,?,?,?,?)',
                           (name,email,phone,hp(password),role,location,datetime.now().isoformat()))
        user_id = cur.lastrowid
        if role == 'provider' and category:
            conn.execute('INSERT INTO providers(user_id,category,bio,hourly_rate,experience) VALUES(?,?,?,?,?)',
                         (user_id,category,bio,float(hourly_rate),'New'))
        conn.commit()
        session['user_id']=user_id; session['role']=role; session['name']=name
        return jsonify({"status":"success","message":f"Welcome, {name}!","role":role,"user_id":user_id,"name":name})
    except sqlite3.IntegrityError:
        return jsonify({"status":"error","message":"Email already registered."}), 409
    finally: conn.close()

@app.route('/api/login', methods=['POST'])
def login():
    d = request.json
    email=d.get('email','').strip(); password=d.get('password','').strip()
    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE email=? AND password_hash=?',(email,hp(password))).fetchone()
    conn.close()
    if not user: return jsonify({"status":"error","message":"Invalid email or password."}), 401
    session['user_id']=user['id']; session['role']=user['role']; session['name']=user['name']
    return jsonify({"status":"success","message":f"Welcome back, {user['name']}!","role":user['role'],"name":user['name'],"user_id":user['id'],"email":user['email']})

@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({"status":"success","message":"Logged out."})

@app.route('/api/me')
def me():
    uid = current_user()
    if not uid: return jsonify({"status":"error","message":"Not logged in."}), 401
    conn = get_db()
    user = conn.execute('SELECT id,name,email,phone,role,location,created_at FROM users WHERE id=?',(uid,)).fetchone()
    conn.close()
    return jsonify({"status":"success","user":dict(user)})

# ─── SERVICES ────────────────────────────────────────────────────────────────
@app.route('/api/services')
def services():
    cats = [
        {"name":"Cleaning",         "icon":"🧹","desc":"Deep home & office cleaning","base_price":299},
        {"name":"Plumbing",         "icon":"🔧","desc":"Pipe repairs, installation & leakage","base_price":399},
        {"name":"Electrical",       "icon":"⚡","desc":"Wiring, switches & appliance fix","base_price":449},
        {"name":"Furniture Repair", "icon":"🪑","desc":"Carpentry, polish & assembly","base_price":349},
        {"name":"Appliance Service","icon":"📺","desc":"AC, washing machine, refrigerator","base_price":499},
        {"name":"Painting",         "icon":"🎨","desc":"Home & office painting services","base_price":599},
        {"name":"Pest Control",     "icon":"🐛","desc":"Safe & effective pest treatment","base_price":799},
        {"name":"Gardening",        "icon":"🌿","desc":"Lawn care and garden maintenance","base_price":299},
    ]
    return jsonify({"status":"success","services":cats})

# ─── PROVIDERS ────────────────────────────────────────────────────────────────
@app.route('/api/providers')
def providers():
    cat = request.args.get('category','')
    loc = request.args.get('location','')
    conn = get_db()
    q = '''SELECT p.id, u.name, u.location, u.phone, p.category, p.bio,
                  p.hourly_rate, p.experience, p.verified, p.avg_rating, p.total_reviews
           FROM providers p JOIN users u ON p.user_id=u.id WHERE 1=1'''
    params = []
    if cat: q += ' AND p.category=?'; params.append(cat)
    if loc: q += ' AND u.location LIKE ?'; params.append(f'%{loc}%')
    rows = conn.execute(q, params).fetchall()
    conn.close()
    return jsonify({"status":"success","providers":[dict(r) for r in rows]})

@app.route('/api/providers/<int:pid>')
def provider_detail(pid):
    conn = get_db()
    p = conn.execute('SELECT p.*,u.name,u.email,u.phone,u.location FROM providers p JOIN users u ON p.user_id=u.id WHERE p.id=?',(pid,)).fetchone()
    revs = conn.execute('SELECT r.*,u.name as reviewer FROM reviews r JOIN users u ON r.user_id=u.id WHERE r.provider_id=? ORDER BY r.created_at DESC LIMIT 10',(pid,)).fetchall()
    conn.close()
    if not p: return jsonify({"status":"error","message":"Provider not found."}), 404
    return jsonify({"status":"success","provider":dict(p),"reviews":[dict(r) for r in revs]})

# ─── BOOKINGS ─────────────────────────────────────────────────────────────────
@app.route('/api/book', methods=['POST'])
def book():
    d = request.json
    user_id=d.get('user_id'); provider_id=d.get('provider_id')
    service=d.get('service',''); address=d.get('address','')
    date=d.get('date',''); time=d.get('time','')
    price=d.get('price',0); notes=d.get('notes','')
    if not user_id or not provider_id or not service or not address or not date or not time:
        return jsonify({"status":"error","message":"All booking fields are required."}), 400
    conn = get_db()
    cur = conn.execute('INSERT INTO bookings(user_id,provider_id,service,address,date,time,price,status,notes,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)',
                       (user_id,provider_id,service,address,date,time,price,'pending',notes,datetime.now().isoformat()))
    conn.commit(); conn.close()
    return jsonify({"status":"success","message":"Booking confirmed! Provider will contact you shortly.","booking_id":cur.lastrowid})

@app.route('/api/my-bookings')
def my_bookings():
    uid = request.args.get('user_id') or current_user()
    if not uid: return jsonify({"status":"error","message":"user_id required."}), 400
    conn = get_db()
    rows = conn.execute('''SELECT b.*,u.name as provider_name,u.phone as provider_phone
                           FROM bookings b JOIN providers p ON b.provider_id=p.id
                           JOIN users u ON p.user_id=u.id
                           WHERE b.user_id=? ORDER BY b.created_at DESC''',(uid,)).fetchall()
    conn.close()
    return jsonify({"status":"success","bookings":[dict(r) for r in rows]})

@app.route('/api/provider-bookings')
def provider_bookings():
    uid = request.args.get('user_id') or current_user()
    if not uid: return jsonify({"status":"error","message":"user_id required."}), 400
    conn = get_db()
    p = conn.execute('SELECT id FROM providers WHERE user_id=?',(uid,)).fetchone()
    if not p: return jsonify({"status":"error","message":"Provider not found."}), 404
    rows = conn.execute('''SELECT b.*,u.name as customer_name,u.phone as customer_phone
                           FROM bookings b JOIN users u ON b.user_id=u.id
                           WHERE b.provider_id=? ORDER BY b.created_at DESC''',(p['id'],)).fetchall()
    conn.close()
    return jsonify({"status":"success","bookings":[dict(r) for r in rows]})

@app.route('/api/bookings/<int:bid>/status', methods=['PATCH'])
def update_booking_status(bid):
    d = request.json
    status = d.get('status','')
    if status not in ['accepted','rejected','completed','cancelled']:
        return jsonify({"status":"error","message":"Invalid status."}), 400
    conn = get_db()
    conn.execute('UPDATE bookings SET status=? WHERE id=?',(status,bid))
    conn.commit(); conn.close()
    return jsonify({"status":"success","message":f"Booking {status}."})

# ─── REVIEWS ──────────────────────────────────────────────────────────────────
@app.route('/api/review', methods=['POST'])
def review():
    d = request.json
    booking_id=d.get('booking_id'); user_id=d.get('user_id')
    provider_id=d.get('provider_id'); rating=int(d.get('rating',0))
    comment=d.get('comment','').strip()
    if not booking_id or not user_id or not provider_id or not rating or not comment:
        return jsonify({"status":"error","message":"All fields required."}), 400
    if not 1 <= rating <= 5:
        return jsonify({"status":"error","message":"Rating must be 1-5."}), 400
    conn = get_db()
    conn.execute('INSERT INTO reviews(booking_id,user_id,provider_id,rating,comment,created_at) VALUES(?,?,?,?,?,?)',
                 (booking_id,user_id,provider_id,rating,comment,datetime.now().isoformat()))
    # Update provider avg rating
    avg = conn.execute('SELECT AVG(rating) as a, COUNT(*) as c FROM reviews WHERE provider_id=?',(provider_id,)).fetchone()
    conn.execute('UPDATE providers SET avg_rating=?,total_reviews=? WHERE id=?',(round(avg['a'],1),avg['c'],provider_id))
    conn.commit(); conn.close()
    return jsonify({"status":"success","message":"Review submitted! Thank you."})

@app.route('/api/reviews/<int:pid>')
def get_reviews(pid):
    conn = get_db()
    rows = conn.execute('SELECT r.*,u.name as reviewer FROM reviews r JOIN users u ON r.user_id=u.id WHERE r.provider_id=? ORDER BY r.created_at DESC',(pid,)).fetchall()
    conn.close()
    return jsonify({"status":"success","reviews":[dict(r) for r in rows]})

# ─── CONTACT ──────────────────────────────────────────────────────────────────
@app.route('/api/contact', methods=['POST'])
def contact():
    d = request.json
    conn = get_db()
    conn.execute('INSERT INTO contacts(name,email,message,created_at) VALUES(?,?,?,?)',
                 (d.get('name'),d.get('email'),d.get('message'),datetime.now().isoformat()))
    conn.commit(); conn.close()
    return jsonify({"status":"success","message":"Message sent! We'll reply within 24 hours."})

# ─── PRICE ESTIMATE ───────────────────────────────────────────────────────────
@app.route('/api/estimate', methods=['POST'])
def estimate():
    d = request.json
    service = d.get('service',''); hours = float(d.get('hours',1))
    base = {"Cleaning":299,"Plumbing":399,"Electrical":449,"Furniture Repair":349,
            "Appliance Service":499,"Painting":599,"Pest Control":799,"Gardening":299}
    if service not in base:
        return jsonify({"status":"error","message":"Unknown service."}), 400
    price = round(base[service] * hours, 2)
    return jsonify({"status":"success","service":service,"hours":hours,"estimated_price":price,
                    "note":"Final price may vary based on work complexity."})

# ─── ADMIN ────────────────────────────────────────────────────────────────────
@app.route('/api/admin/stats')
def admin_stats():
    conn = get_db()
    stats = {
        "total_users":      conn.execute("SELECT COUNT(*) FROM users WHERE role='user'").fetchone()[0],
        "total_providers":  conn.execute("SELECT COUNT(*) FROM providers").fetchone()[0],
        "total_bookings":   conn.execute("SELECT COUNT(*) FROM bookings").fetchone()[0],
        "pending_bookings": conn.execute("SELECT COUNT(*) FROM bookings WHERE status='pending'").fetchone()[0],
        "completed_bookings":conn.execute("SELECT COUNT(*) FROM bookings WHERE status='completed'").fetchone()[0],
        "total_revenue":    conn.execute("SELECT COALESCE(SUM(price),0) FROM bookings WHERE status='completed'").fetchone()[0],
        "total_reviews":    conn.execute("SELECT COUNT(*) FROM reviews").fetchone()[0],
    }
    conn.close()
    return jsonify({"status":"success","stats":stats})

@app.route('/api/admin/users')
def admin_users():
    conn = get_db()
    users = conn.execute('SELECT id,name,email,phone,role,location,created_at FROM users ORDER BY created_at DESC').fetchall()
    conn.close()
    return jsonify({"status":"success","users":[dict(u) for u in users]})

@app.route('/api/admin/bookings')
def admin_bookings():
    conn = get_db()
    rows = conn.execute('''SELECT b.*, cu.name as customer, pu.name as provider
                           FROM bookings b JOIN users cu ON b.user_id=cu.id
                           JOIN providers p ON b.provider_id=p.id JOIN users pu ON p.user_id=pu.id
                           ORDER BY b.created_at DESC''').fetchall()
    conn.close()
    return jsonify({"status":"success","bookings":[dict(r) for r in rows]})

@app.route('/api/admin/providers/<int:pid>/verify', methods=['PATCH'])
def verify_provider(pid):
    conn = get_db()
    conn.execute('UPDATE providers SET verified=1 WHERE id=?',(pid,))
    conn.commit(); conn.close()
    return jsonify({"status":"success","message":"Provider verified."})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=True)
