from fastapi import FastAPI, Form, File, UploadFile, Cookie
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from passlib.context import CryptContext
from typing import Optional
import sqlite3
import uuid
import os
import shutil

app = FastAPI(title="Mustafa Properties Enterprise")

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def init_db():
    conn = sqlite3.connect("properties.db")
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        role TEXT,
        name TEXT,
        email TEXT UNIQUE,
        password TEXT,
        cnic TEXT,
        phone TEXT,
        whatsapp TEXT,
        agency TEXT,
        verified INTEGER DEFAULT 0
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS properties (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        owner_id INTEGER,
        title TEXT,
        purpose TEXT,
        prop_type TEXT,
        city TEXT,
        society_sector TEXT,
        location_text TEXT,
        area TEXT,
        price TEXT,
        image_url TEXT,
        description TEXT
    )""")
    c.execute("SELECT COUNT(*) FROM users")
    if c.fetchone()[0] == 0:
        c.execute(
            "INSERT INTO users (role, name, email, password, cnic, phone, whatsapp, agency, verified) VALUES (?,?,?,?,?,?,?,?,?)",
            (
                "admin",
                "Super Admin",
                "admin@mustafa.pk",
                hash_password("admin123"),
                "00000-0000000-0",
                "0300-0000000",
                "923000000000",
                "Mustafa Head Office",
                1,
            ),
        )
        c.execute(
            "INSERT INTO users (role, name, email, password, cnic, phone, whatsapp, agency, verified) VALUES (?,?,?,?,?,?,?,?,?)",
            (
                "dealer",
                "Mustafa Estate",
                "dealer@mustafa.pk",
                hash_password("1234"),
                "37405-1234567-1",
                "0300-1234567",
                "923001234567",
                "Mustafa Properties & Builders",
                1,
            ),
        )
        dealer_id = c.lastrowid
        sample_props = [
            (
                dealer_id,
                "5 Marla Brand New Double Story House",
                "For Sale",
                "House",
                "Islamabad",
                "G-13",
                "Street 14, near main road, G-13 Islamabad",
                "5 Marla",
                "2.65 Crore",
                "https://images.unsplash.com/photo-1600596542815-ffad4c1539a9?w=800",
                "Corner house near main road, solid construction, gas and electricity available.",
            ),
            (
                dealer_id,
                "10 Marla Residential Plot in Phase 2",
                "For Sale",
                "Plot",
                "Rawalpindi",
                "DHA Phase 2",
                "Sector E, DHA Phase 2 Rawalpindi",
                "10 Marla",
                "3.20 Crore",
                "https://images.unsplash.com/photo-1500382017468-9049fed747ef?w=800",
                "Level plot, possession available, ideal for family home.",
            ),
            (
                dealer_id,
                "2 Bed Luxury Apartment on Rent",
                "For Rent",
                "Flat",
                "Islamabad",
                "F-11",
                "F-11 Markaz side, Islamabad",
                "1100 Sq Ft",
                "85,000 / Month",
                "https://images.unsplash.com/photo-1522708323590-d24dbb6b0267?w=800",
                "Furnished flat with lift backup, covered parking and 24/7 security.",
            ),
        ]
        c.executemany(
            "INSERT INTO properties (owner_id, title, purpose, prop_type, city, society_sector, location_text, area, price, image_url, description) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            sample_props,
        )
    conn.commit()
    conn.close()


init_db()

sessions = {}


def get_current_user(session_id: Optional[str]):
    if not session_id or session_id not in sessions:
        return None
    user_id = sessions[session_id]
    conn = sqlite3.connect("properties.db")
    conn.row_factory = sqlite3.Row
    user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    return dict(user) if user else None


def save_uploaded_file(file: Optional[UploadFile]) -> str:
    if not file or not file.filename:
        return ""
    ext = os.path.splitext(file.filename)[1]
    unique_name = f"{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(UPLOAD_DIR, unique_name)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return f"/uploads/{unique_name}"


def render_page(content: str, user=None):
    if user:
        status_icon = "✅" if user["verified"] else "⏳ Pending"
        admin_btn = (
            '<a href="/admin" class="btn" style="background:#ef4444; color:white;">🛡️ Admin Panel</a>'
            if user["role"] == "admin"
            else ""
        )
        label = (
            f"🛡️ {user['name']}"
            if user["role"] == "admin"
            else (
                f"🏢 {user['agency']}"
                if user["role"] == "dealer"
                else f"👤 {user['name']}"
            )
        )
        nav_auth = f"""
            <span class="badge">{label} ({status_icon})</span>
            {admin_btn}
            <a href="/dashboard" class="btn btn-gold">+ Post / Dashboard</a>
            <a href="/logout" class="btn btn-outline">Logout</a>
        """
    else:
        nav_auth = '<a href="/auth" class="btn btn-gold">Login / Register</a>'

    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Mustafa Properties | Islamabad & Rawalpindi</title>
        <style>
            :root {{ --primary: #0f3d2e; --accent: #d4af37; --bg: #f4f6f8; --card: #ffffff; --text: #1e293b; }}
            * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }}
            body {{ background: var(--bg); color: var(--text); }}
            header {{ background: var(--primary); color: white; padding: 15px 5%; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; box-shadow: 0 4px 12px rgba(0,0,0,0.15); }}
            .logo {{ font-size: 1.6rem; font-weight: 800; color: white; text-decoration: none; }}
            .logo span {{ color: var(--accent); }}
            .nav-links {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }}
            .btn {{ padding: 9px 15px; border-radius: 6px; text-decoration: none; font-weight: 600; font-size: 0.88rem; cursor: pointer; border: none; display: inline-block; transition: 0.2s; }}
            .btn-gold {{ background: var(--accent); color: #0f3d2e; }}
            .btn-gold:hover {{ background: #e5c158; }}
            .btn-primary {{ background: var(--primary); color: white; }}
            .btn-outline {{ border: 1px solid white; color: white; background: transparent; }}
            .btn-danger {{ background: #dc2626; color: white; padding: 6px 12px; font-size: 0.8rem; }}
            .btn-success {{ background: #16a34a; color: white; padding: 6px 12px; font-size: 0.8rem; }}
            .btn-wa {{ background: #25D366; color: white; font-size: 0.85rem; padding: 7px 12px; }}
            .badge {{ background: rgba(255,255,255,0.15); padding: 6px 12px; border-radius: 20px; font-size: 0.85rem; }}
            .hero {{ background: linear-gradient(135deg, #0f3d2e 0%, #1b5e46 100%); color: white; padding: 45px 5%; text-align: center; }}
            .hero h1 {{ font-size: 2.1rem; margin-bottom: 10px; }}
            .hero p {{ opacity: 0.9; margin-bottom: 25px; }}
            .filter-bar {{ background: white; padding: 18px; border-radius: 12px; max-width: 1050px; margin: 0 auto; display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; box-shadow: 0 10px 25px rgba(0,0,0,0.15); }}
            input, select, textarea {{ width: 100%; padding: 10px 12px; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 0.95rem; }}
            .container {{ max-width: 1200px; margin: 35px auto; padding: 0 5%; }}
            .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 24px; }}
            .card {{ background: var(--card); border-radius: 12px; overflow: hidden; box-shadow: 0 4px 15px rgba(0,0,0,0.06); border: 1px solid #e2e8f0; display: flex; flex-direction: column; }}
            .card img {{ width: 100%; height: 210px; object-fit: cover; }}
            .card-body {{ padding: 18px; flex: 1; display: flex; flex-direction: column; justify-content: space-between; }}
            .tag {{ display: inline-block; padding: 4px 10px; border-radius: 4px; font-size: 0.78rem; font-weight: 700; text-transform: uppercase; margin-bottom: 8px; }}
            .tag-sale {{ background: #dcfce7; color: #166534; }}
            .tag-rent {{ background: #dbeafe; color: #1e40af; }}
            .price {{ font-size: 1.35rem; font-weight: 800; color: var(--primary); margin: 6px 0; }}
            .meta {{ color: #64748b; font-size: 0.9rem; margin-bottom: 10px; }}
            .dealer-box {{ background: #f8fafc; padding: 10px; border-radius: 8px; margin-top: 12px; border-top: 1px solid #e2e8f0; font-size: 0.85rem; }}
            .form-box {{ background: white; padding: 28px; border-radius: 12px; box-shadow: 0 4px 20px rgba(0,0,0,0.08); max-width: 650px; margin: 20px auto; }}
            .form-group {{ margin-bottom: 14px; }}
            label {{ display: block; font-weight: 600; margin-bottom: 5px; font-size: 0.9rem; }}
            .two-col {{ display: grid; grid-template-columns: 1fr 1fr; gap: 25px; }}
            table {{ width: 100%; border-collapse: collapse; background: white; border-radius: 10px; overflow: hidden; box-shadow: 0 4px 15px rgba(0,0,0,0.05); }}
            th, td {{ padding: 12px 15px; text-align: left; border-bottom: 1px solid #e2e8f0; font-size: 0.9rem; }}
            th {{ background: var(--primary); color: white; }}
            @media(max-width: 768px) {{ .two-col {{ grid-template-columns: 1fr; }} }}
            footer {{ text-align: center; padding: 25px; color: #64748b; margin-top: 50px; border-top: 1px solid #e2e8f0; }}
        </style>
    </head>
    <body>
        <header>
            <a href="/" class="logo">Mustafa<span>Properties</span></a>
            <div class="nav-links">
                <a href="/" style="color:white; text-decoration:none; font-weight:600;">Home</a>
                {nav_auth}
            </div>
        </header>
        {content}
        <footer>© 2026 Mustafa Properties — Islamabad & Rawalpindi Real Estate Portal</footer>
    </body>
    </html>
    """


@app.get("/", response_class=HTMLResponse)
def home(
    city: str = "",
    purpose: str = "",
    prop_type: str = "",
    sector: str = "",
    session_id: Optional[str] = Cookie(default=None),
):
    user = get_current_user(session_id)
    conn = sqlite3.connect("properties.db")
    conn.row_factory = sqlite3.Row
    query = """
        SELECT p.*, u.name as owner_name, u.agency, u.whatsapp, u.phone, u.role, u.verified
        FROM properties p
        LEFT JOIN users u ON p.owner_id = u.id
        WHERE 1=1
    """
    params = []
    if city:
        query += " AND p.city = ?"
        params.append(city)
    if purpose:
        query += " AND p.purpose = ?"
        params.append(purpose)
    if prop_type:
        query += " AND p.prop_type = ?"
        params.append(prop_type)
    if sector:
        query += " AND (p.society_sector LIKE ? OR p.location_text LIKE ?)"
        params.extend([f"%{sector}%", f"%{sector}%"])
    query += " ORDER BY p.id DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()

    cards_html = ""
    for r in rows:
        tag_cls = "tag-sale" if r["purpose"] == "For Sale" else "tag-rent"
        img = (
            r["image_url"]
            if r["image_url"]
            else "https://images.unsplash.com/photo-1560518883-ce09059eeffa?w=800"
        )
        agency_label = (
            f"🏢 {r['agency']}" if r["agency"] else f"👤 {r['owner_name']}"
        )
        verified_badge = (
            '<span style="color:#16a34a; font-weight:700;">✅ Verified</span>'
            if r["verified"]
            else '<span style="color:#d97706;">⏳ Unverified</span>'
        )
        wa_num = r["whatsapp"] or r["phone"] or ""
        loc_line = (
            r["location_text"]
            if r["location_text"]
            else f"{r['society_sector']}, {r['city']}"
        )
        wa_btn = (
            f'<a href="https://wa.me/{wa_num}" target="_blank" class="btn btn-wa">💬 WhatsApp</a>'
            if wa_num
            else ""
        )

        cards_html += f"""
        <div class="card">
            <img src="{img}" alt="Property">
            <div class="card-body">
                <div>
                    <span class="tag {tag_cls}">{r['purpose']} • {r['prop_type']}</span>
                    <h3>{r['title']}</h3>
                    <div class="price">PKR {r['price']}</div>
                    <div class="meta">📍 <b>{loc_line}</b> | 📐 {r['area']}</div>
                    <p style="font-size:0.9rem; color:#475569; margin-bottom:10px;">{r['description']}</p>
                </div>
                <div>
                    <div style="display:flex; gap:8px; flex-wrap:wrap; margin-bottom:10px;">
                        {wa_btn}
                    </div>
                    <div class="dealer-box">
                        <b>{agency_label}</b> {verified_badge}<br>
                        📞 {r['phone']}
                    </div>
                </div>
            </div>
        </div>
        """

    if not cards_html:
        cards_html = "<p style='text-align:center; grid-column:1/-1; padding:40px; background:white; border-radius:10px;'>کوئی پراپرٹی نہیں ملی۔ فلٹر تبدیل کر کے دوبارہ تلاش کریں۔</p>"

    body = f"""
    <section class="hero">
        <h1>اسلام آباد اور راولپنڈی میں اپنا خوابوں کا گھر تلاش کریں</h1>
        <p>تصدیق شدہ ڈیلرز، براہِ راست رابطہ، واضح لوکیشن اور شفاف قیمتیں</p>
        <form method="get" action="/" class="filter-bar">
            <select name="city">
                <option value="">تمام شہر (All Cities)</option>
                <option value="Islamabad" {'selected' if city=='Islamabad' else ''}>Islamabad</option>
                <option value="Rawalpindi" {'selected' if city=='Rawalpindi' else ''}>Rawalpindi</option>
            </select>
            <select name="purpose">
                <option value="">خرید و کرایہ (All)</option>
                <option value="For Sale" {'selected' if purpose=='For Sale' else ''}>For Sale (برائے فروخت)</option>
                <option value="For Rent" {'selected' if purpose=='For Rent' else ''}>For Rent (برائے کرایہ)</option>
            </select>
            <select name="prop_type">
                <option value="">قسم (Property Type)</option>
                <option value="House" {'selected' if prop_type=='House' else ''}>House (گھر)</option>
                <option value="Flat" {'selected' if prop_type=='Flat' else ''}>Flat (فلیٹ)</option>
                <option value="Plot" {'selected' if prop_type=='Plot' else ''}>Plot (پلاٹ)</option>
                <option value="Commercial" {'selected' if prop_type=='Commercial' else ''}>Commercial</option>
            </select>
            <input type="text" name="sector" placeholder="Sector / Society / Location" value="{sector}">
            <button type="submit" class="btn btn-gold">🔍 Search</button>
        </form>
    </section>
    <div class="container">
        <h2 style="margin-bottom:20px;">تازہ ترین پراپرٹیز ({len(rows)})</h2>
        <div class="grid">{cards_html}</div>
    </div>
    """
    return render_page(body, user)


@app.get("/auth", response_class=HTMLResponse)
def auth_page(msg: str = ""):
    alert = (
        f"<div style='background:#fee2e2; color:#991b1b; padding:12px; border-radius:8px; margin-bottom:15px; text-align:center;'>{msg}</div>"
        if msg
        else ""
    )
    body = f"""
    <div class="container">
        {alert}
        <div class="two-col">
            <div class="form-box" style="margin:0; max-width:100%;">
                <h2 style="margin-bottom:15px; color:var(--primary);">🔐 Login (محفوظ لاگ ان)</h2>
                <form method="post" action="/login">
                    <div class="form-group"><label>Email</label><input type="email" name="email" required placeholder="dealer@mustafa.pk"></div>
                    <div class="form-group"><label>Password</label><input type="password" name="password" required placeholder="1234"></div>
                    <button type="submit" class="btn btn-primary" style="width:100%;">Login</button>
                </form>
                <div style="margin-top:15px; padding:10px; background:#f8fafc; border-radius:6px; font-size:0.83rem; color:#475569;">
                    <b>ٹیسٹ اکاؤنٹس:</b><br>
                    • ڈیلر: <b>dealer@mustafa.pk</b> / <b>1234</b><br>
                    • ایڈمن: <b>admin@mustafa.pk</b> / <b>admin123</b>
                </div>
            </div>

            <div class="form-box" style="margin:0; max-width:100%;">
                <h2 style="margin-bottom:15px; color:var(--primary);">📝 New Registration</h2>
                <form method="post" action="/register">
                    <div class="form-group">
                        <label>Account Type (اکاؤنٹ کی قسم)</label>
                        <select name="role" required>
                            <option value="client">Client / Individual (فوری تصدیق)</option>
                            <option value="dealer">Property Dealer / Agency (ایڈمن تصدیق ضروری)</option>
                        </select>
                    </div>
                    <div class="form-group"><label>Full Name</label><input type="text" name="name" required></div>
                    <div class="form-group"><label>Email</label><input type="email" name="email" required></div>
                    <div class="form-group"><label>Password</label><input type="password" name="password" required></div>
                    <div class="form-group"><label>CNIC Number</label><input type="text" name="cnic" placeholder="37405-0000000-0" required></div>
                    <div class="form-group"><label>Mobile Number</label><input type="text" name="phone" placeholder="0300-0000000" required></div>
                    <div class="form-group"><label>WhatsApp Number (92300...)</label><input type="text" name="whatsapp" placeholder="923000000000"></div>
                    <div class="form-group"><label>Agency Name (صرف ڈیلر کے لیے)</label><input type="text" name="agency" placeholder="مثلاً: Mustafa Properties"></div>
                    <button type="submit" class="btn btn-gold" style="width:100%;">Create Account</button>
                </form>
            </div>
        </div>
    </div>
    """
    return render_page(body)


@app.post("/register")
def register(
    role: str = Form(...),
    name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    cnic: str = Form(...),
    phone: str = Form(...),
    whatsapp: str = Form(""),
    agency: str = Form(""),
):
    conn = sqlite3.connect("properties.db")
    is_verified = 1 if role == "client" else 0
    hashed_pw = hash_password(password)
    try:
        c = conn.cursor()
        c.execute(
            "INSERT INTO users (role, name, email, password, cnic, phone, whatsapp, agency, verified) VALUES (?,?,?,?,?,?,?,?,?)",
            (role, name, email, hashed_pw, cnic, phone, whatsapp, agency, is_verified),
        )
        conn.commit()
        user_id = c.lastrowid
    except sqlite3.IntegrityError:
        conn.close()
        return RedirectResponse(
            url="/auth?msg=یہ ای میل پہلے سے رجسٹرڈ ہے!", status_code=303
        )
    conn.close()
    sid = str(uuid.uuid4())
    sessions[sid] = user_id
    resp = RedirectResponse(url="/dashboard", status_code=303)
    resp.set_cookie(key="session_id", value=sid)
    return resp


@app.post("/login")
def login(email: str = Form(...), password: str = Form(...)):
    conn = sqlite3.connect("properties.db")
    conn.row_factory = sqlite3.Row
    user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    conn.close()
    if not user or not verify_password(password, user["password"]):
        return RedirectResponse(
            url="/auth?msg=ای میل یا پاس ورڈ غلط ہے!", status_code=303
        )
    sid = str(uuid.uuid4())
    sessions[sid] = user["id"]
    target = "/admin" if user["role"] == "admin" else "/dashboard"
    resp = RedirectResponse(url=target, status_code=303)
    resp.set_cookie(key="session_id", value=sid)
    return resp


@app.get("/logout")
def logout(session_id: Optional[str] = Cookie(default=None)):
    if session_id in sessions:
        del sessions[session_id]
    resp = RedirectResponse(url="/", status_code=303)
    resp.delete_cookie("session_id")
    return resp


@app.get("/admin", response_class=HTMLResponse)
def admin_panel(session_id: Optional[str] = Cookie(default=None)):
    user = get_current_user(session_id)
    if not user or user["role"] != "admin":
        return RedirectResponse(
            url="/auth?msg=صرف ایڈمن اس صفحے تک رسائی رکھتا ہے!", status_code=303
        )

    conn = sqlite3.connect("properties.db")
    conn.row_factory = sqlite3.Row
    users = conn.execute(
        "SELECT * FROM users WHERE role != 'admin' ORDER BY id DESC"
    ).fetchall()
    props = conn.execute(
        "SELECT p.*, u.name as owner_name FROM properties p LEFT JOIN users u ON p.owner_id = u.id ORDER BY p.id DESC"
    ).fetchall()
    conn.close()

    users_rows = ""
    for u in users:
        badge = (
            '<span style="color:#16a34a; font-weight:700;">✅ Verified</span>'
            if u["verified"]
            else '<span style="color:#dc2626; font-weight:700;">⏳ Pending</span>'
        )
        action_btn = f'<form method="post" action="/admin/toggle-verify/{u["id"]}" style="margin:0;"><button class="btn {"btn-danger" if u["verified"] else "btn-success"}">{"Revoke" if u["verified"] else "Approve ✅"}</button></form>'
        users_rows += f"""
        <tr>
            <td><b>{u['name']}</b><br><small>{u['agency'] or '-'}</small></td>
            <td>{u['role'].title()}</td>
            <td>{u['cnic']}</td>
            <td>{u['phone']}</td>
            <td>{badge}</td>
            <td>{action_btn}</td>
        </tr>
        """

    props_rows = ""
    for p in props:
        loc_text = p["location_text"] or f"{p['society_sector']}, {p['city']}"
        props_rows += f"""
        <tr>
            <td><b>{p['title']}</b><br><small>{loc_text}</small></td>
            <td>{p['owner_name']}</td>
            <td>PKR {p['price']}</td>
            <td>
                <form method="post" action="/admin/delete-prop/{p['id']}" style="margin:0;">
                    <button class="btn btn-danger">🗑️ Remove</button>
                </form>
            </td>
        </tr>
        """

    body = f"""
    <div class="container">
        <h2 style="margin-bottom:20px; color:var(--primary);">🛡️ Admin Control & Verification Panel</h2>
        
        <h3 style="margin-bottom:12px;">👥 صارفین اور ڈیلرز کی تصدیق ({len(users)})</h3>
        <div style="overflow-x:auto; margin-bottom:35px;">
            <table>
                <thead><tr><th>Name / Agency</th><th>Role</th><th>CNIC</th><th>Phone</th><th>Status</th><th>Action</th></tr></thead>
                <tbody>{users_rows}</tbody>
            </table>
        </div>

        <h3 style="margin-bottom:12px;">🏠 تمام پوسٹ کردہ پراپرٹیز ({len(props)})</h3>
        <div style="overflow-x:auto;">
            <table>
                <thead><tr><th>Property</th><th>Posted By</th><th>Price</th><th>Action</th></tr></thead>
                <tbody>{props_rows}</tbody>
            </table>
        </div>
    </div>
    """
    return render_page(body, user)


@app.post("/admin/toggle-verify/{target_id}")
def toggle_verify(target_id: int, session_id: Optional[str] = Cookie(default=None)):
    user = get_current_user(session_id)
    if user and user["role"] == "admin":
        conn = sqlite3.connect("properties.db")
        curr = conn.execute(
            "SELECT verified FROM users WHERE id = ?", (target_id,)
        ).fetchone()
        if curr:
            new_val = 0 if curr[0] == 1 else 1
            conn.execute(
                "UPDATE users SET verified = ? WHERE id = ?", (new_val, target_id)
            )
            conn.commit()
        conn.close()
    return RedirectResponse(url="/admin", status_code=303)


@app.post("/admin/delete-prop/{prop_id}")
def admin_delete_prop(prop_id: int, session_id: Optional[str] = Cookie(default=None)):
    user = get_current_user(session_id)
    if user and user["role"] == "admin":
        conn = sqlite3.connect("properties.db")
        conn.execute("DELETE FROM properties WHERE id = ?", (prop_id,))
        conn.commit()
        conn.close()
    return RedirectResponse(url="/admin", status_code=303)


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(session_id: Optional[str] = Cookie(default=None)):
    user = get_current_user(session_id)
    if not user:
        return RedirectResponse(url="/auth", status_code=303)

    conn = sqlite3.connect("properties.db")
    conn.row_factory = sqlite3.Row
    my_props = conn.execute(
        "SELECT * FROM properties WHERE owner_id = ? ORDER BY id DESC", (user["id"],)
    ).fetchall()
    conn.close()

    status_banner = (
        '<span style="color:#16a34a;">✅ Verified Account</span>'
        if user["verified"]
        else '<span style="color:#d97706;">⏳ آپ کا ڈیلر اکاؤنٹ ایڈمن کی تصدیق کا منتظر ہے</span>'
    )

    list_html = ""
    for p in my_props:
        loc_display = (
            p["location_text"]
            if p["location_text"]
            else f"{p['society_sector']}, {p['city']}"
        )
        list_html += f"""
        <div style="background:white; padding:15px; border-radius:8px; margin-bottom:12px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; border:1px solid #e2e8f0;">
            <div>
                <b>{p['title']}</b> ({p['purpose']} - {p['prop_type']})<br>
                <small style="color:#64748b;">📍 {loc_display} | 💰 PKR {p['price']}</small>
            </div>
            <div style="display:flex; gap:8px;">
                <a href="/edit/{p['id']}" class="btn btn-primary" style="padding:6px 12px; font-size:0.8rem;">✏️ Edit</a>
                <form method="post" action="/delete/{p['id']}" style="margin:0;">
                    <button type="submit" class="btn btn-danger">🗑️ Delete</button>
                </form>
            </div>
        </div>
        """

    body = f"""
    <div class="container">
        <div style="background:white; padding:20px; border-radius:10px; margin-bottom:25px; border-left:5px solid var(--accent);">
            <h2>خوش آمدید، {user['name']} — {status_banner}</h2>
            <p style="color:#64748b; margin-top:5px;">CNIC: {user['cnic']} | Phone: {user['phone']} {('| Agency: ' + user['agency']) if user['agency'] else ''}</p>
        </div>

        <div class="two-col">
            <div class="form-box" style="margin:0; max-width:100%;">
                <h3 style="margin-bottom:15px; color:var(--primary);">➕ نئی پراپرٹی پوسٹ کریں</h3>
                <form method="post" action="/add-property" enctype="multipart/form-data">
                    <div class="form-group"><label>Title (عنوان)</label><input type="text" name="title" placeholder="مثلاً: 5 Marla House for Sale in G-13" required></div>
                    <div class="form-group">
                        <label>Purpose (مقصد)</label>
                        <select name="purpose"><option value="For Sale">For Sale (فروخت)</option><option value="For Rent">For Rent (کرایہ)</option></select>
                    </div>
                    <div class="form-group">
                        <label>Property Type (قسم)</label>
                        <select name="prop_type"><option value="House">House</option><option value="Flat">Flat</option><option value="Plot">Plot</option><option value="Commercial">Commercial</option></select>
                    </div>
                    <div class="form-group">
                        <label>City (شہر منتخب کریں)</label>
                        <select name="city"><option value="Islamabad">Islamabad</option><option value="Rawalpindi">Rawalpindi</option></select>
                    </div>
                    <div class="form-group"><label>Sector / Society</label><input type="text" name="society_sector" placeholder="مثلاً: F-10, G-13, Bahria Town Phase 7" required></div>
                    <div class="form-group"><label>Location (خود لوکیشن لکھیں)</label><input type="text" name="location_text" placeholder="مثلاً: Street 5, Sector G-9/2, Islamabad" required></div>
                    <div class="form-group"><label>Area / Size (رقبہ)</label><input type="text" name="area" placeholder="مثلاً: 5 Marla / 1 Kanal" required></div>
                    <div class="form-group"><label>Price (قیمت PKR میں)</label><input type="text" name="price" placeholder="مثلاً: 2.50 Crore یا 75,000 / Month" required></div>
                    <div class="form-group">
                        <label>📸 Upload Property Photo (گیلری / فولڈر سے تصویر منتخب کریں)</label>
                        <input type="file" name="image_file" accept="image/*">
                    </div>
                    <div class="form-group"><label>یا تصویر کا لنک (Optional URL)</label><input type="url" name="image_url" placeholder="https://..."></div>
                    <div class="form-group"><label>Details (تفصیل)</label><textarea name="description" rows="3" placeholder="کمرے، منزل، سہولیات وغیرہ لکھیں..."></textarea></div>
                    <button type="submit" class="btn btn-gold" style="width:100%;">Publish Property</button>
                </form>
            </div>

            <div>
                <h3 style="margin-bottom:15px;">📋 میری پوسٹ کردہ پراپرٹیز ({len(my_props)})</h3>
                {list_html if list_html else '<p style="background:white; padding:20px; border-radius:8px;">ابھی تک آپ نے کوئی پراپرٹی پوسٹ نہیں کی۔</p>'}
            </div>
        </div>
    </div>
    """
    return render_page(body, user)


@app.post("/add-property")
def add_property(
    title: str = Form(...),
    purpose: str = Form(...),
    prop_type: str = Form(...),
    city: str = Form(...),
    society_sector: str = Form(...),
    location_text: str = Form(...),
    area: str = Form(...),
    price: str = Form(...),
    image_url: str = Form(""),
    description: str = Form(""),
    image_file: Optional[UploadFile] = File(None),
    session_id: Optional[str] = Cookie(default=None),
):
    user = get_current_user(session_id)
    if not user:
        return RedirectResponse(url="/auth", status_code=303)
    uploaded_path = save_uploaded_file(image_file)
    final_img = uploaded_path if uploaded_path else image_url
    conn = sqlite3.connect("properties.db")
    conn.execute(
        "INSERT INTO properties (owner_id, title, purpose, prop_type, city, society_sector, location_text, area, price, image_url, description) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (
            user["id"],
            title,
            purpose,
            prop_type,
            city,
            society_sector,
            location_text,
            area,
            price,
            final_img,
            description,
        ),
    )
    conn.commit()
    conn.close()
    return RedirectResponse(url="/dashboard", status_code=303)


@app.get("/edit/{prop_id}", response_class=HTMLResponse)
def edit_page(prop_id: int, session_id: Optional[str] = Cookie(default=None)):
    user = get_current_user(session_id)
    if not user:
        return RedirectResponse(url="/auth", status_code=303)
    conn = sqlite3.connect("properties.db")
    conn.row_factory = sqlite3.Row
    p = conn.execute(
        "SELECT * FROM properties WHERE id = ? AND owner_id = ?",
        (prop_id, user["id"]),
    ).fetchone()
    conn.close()
    if not p:
        return RedirectResponse(url="/dashboard", status_code=303)

    body = f"""
    <div class="container">
        <div class="form-box">
            <h2 style="margin-bottom:15px;">✏️ پراپرٹی میں تبدیلی کریں</h2>
            <form method="post" action="/edit/{prop_id}" enctype="multipart/form-data">
                <div class="form-group"><label>Title</label><input type="text" name="title" value="{p['title']}" required></div>
                <div class="form-group"><label>Purpose</label>
                    <select name="purpose">
                        <option value="For Sale" {'selected' if p['purpose']=='For Sale' else ''}>For Sale</option>
                        <option value="For Rent" {'selected' if p['purpose']=='For Rent' else ''}>For Rent</option>
                    </select>
                </div>
                <div class="form-group"><label>City</label>
                    <select name="city">
                        <option value="Islamabad" {'selected' if p['city']=='Islamabad' else ''}>Islamabad</option>
                        <option value="Rawalpindi" {'selected' if p['city']=='Rawalpindi' else ''}>Rawalpindi</option>
                    </select>
                </div>
                <div class="form-group"><label>Sector / Society</label><input type="text" name="society_sector" value="{p['society_sector']}" required></div>
                <div class="form-group"><label>Location</label><input type="text" name="location_text" value="{p['location_text'] or ''}" required></div>
                <div class="form-group"><label>Area</label><input type="text" name="area" value="{p['area']}" required></div>
                <div class="form-group"><label>Price</label><input type="text" name="price" value="{p['price']}" required></div>
                <div class="form-group"><label>📸 نئی تصویر اپ لوڈ کریں (اختیاری)</label><input type="file" name="image_file" accept="image/*"></div>
                <div class="form-group"><label>Photo URL</label><input type="url" name="image_url" value="{p['image_url']}"></div>
                <div class="form-group"><label>Description</label><textarea name="description" rows="3">{p['description']}</textarea></div>
                <button type="submit" class="btn btn-gold" style="width:100%;">Save Changes</button>
            </form>
        </div>
    </div>
    """
    return render_page(body, user)


@app.post("/edit/{prop_id}")
def update_property(
    prop_id: int,
    title: str = Form(...),
    purpose: str = Form(...),
    city: str = Form(...),
    society_sector: str = Form(...),
    location_text: str = Form(...),
    area: str = Form(...),
    price: str = Form(...),
    image_url: str = Form(""),
    description: str = Form(""),
    image_file: Optional[UploadFile] = File(None),
    session_id: Optional[str] = Cookie(default=None),
):
    user = get_current_user(session_id)
    if not user:
        return RedirectResponse(url="/auth", status_code=303)
    uploaded_path = save_uploaded_file(image_file)
    final_img = uploaded_path if uploaded_path else image_url
    conn = sqlite3.connect("properties.db")
    conn.execute(
        "UPDATE properties SET title=?, purpose=?, city=?, society_sector=?, location_text=?, area=?, price=?, image_url=?, description=? WHERE id=? AND owner_id=?",
        (
            title,
            purpose,
            city,
            society_sector,
            location_text,
            area,
            price,
            final_img,
            description,
            prop_id,
            user["id"],
        ),
    )
    conn.commit()
    conn.close()
    return RedirectResponse(url="/dashboard", status_code=303)


@app.post("/delete/{prop_id}")
def delete_property(prop_id: int, session_id: Optional[str] = Cookie(default=None)):
    user = get_current_user(session_id)
    if user:
        conn = sqlite3.connect("properties.db")
        conn.execute(
            "DELETE FROM properties WHERE id = ? AND owner_id = ?",
            (prop_id, user["id"]),
        )
        conn.commit()
        conn.close()
    return RedirectResponse(url="/dashboard", status_code=303)