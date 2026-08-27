
import os, sqlite3, secrets
from functools import wraps
from flask import Flask, request, jsonify, render_template, redirect, url_for, session, flash

app=Flask(__name__)
app.secret_key=os.environ.get("SECRET_KEY", secrets.token_hex(32))
DB=os.environ.get("ZENIX_DB","zenix_ro_pro.db")
ADMIN_USER=os.environ.get("ADMIN_USER","admin")
ADMIN_PASS=os.environ.get("ADMIN_PASS","change-me-now")

def conn():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c

def init():
    c=conn()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS products(
      id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, price REAL NOT NULL,
      delivery REAL NOT NULL DEFAULT 120, stock INTEGER NOT NULL DEFAULT 0,
      cod INTEGER NOT NULL DEFAULT 1, description TEXT DEFAULT '', active INTEGER DEFAULT 1);
    CREATE TABLE IF NOT EXISTS replies(
      id INTEGER PRIMARY KEY AUTOINCREMENT, keyword TEXT NOT NULL, reply TEXT NOT NULL, active INTEGER DEFAULT 1);
    CREATE TABLE IF NOT EXISTS orders(
      id INTEGER PRIMARY KEY AUTOINCREMENT, product_id INTEGER, name TEXT, phone TEXT,
      address TEXT, qty INTEGER DEFAULT 1, status TEXT DEFAULT 'New',
      created_at TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
    """)
    if not c.execute("SELECT 1 FROM products LIMIT 1").fetchone():
        c.execute("INSERT INTO products(name,price,delivery,stock,cod,description) VALUES(?,?,?,?,?,?)",
                  ("Sunset Lamp",700,120,10,1,"Premium Sunset Lamp"))
    defaults={
      "shop_name":"Zenix Ro","bot_enabled":"1",
      "greeting":"আসসালামু আলাইকুম! Zenix Ro-তে স্বাগতম। কী জানতে চান?",
      "fallback":"আপনার প্রশ্নটি বুঝতে পারিনি। পণ্যের নাম বা ‘দাম’, ‘ডেলিভারি’, ‘অর্ডার’ লিখুন।"
    }
    for k,v in defaults.items(): c.execute("INSERT OR IGNORE INTO settings VALUES(?,?)",(k,v))
    c.commit(); c.close()

def S():
    c=conn(); d={r["key"]:r["value"] for r in c.execute("SELECT * FROM settings")}; c.close(); return d

def login_required(f):
    @wraps(f)
    def w(*a,**kw):
        if not session.get("admin"): return redirect(url_for("login"))
        return f(*a,**kw)
    return w

def reply_for(text):
    text=(text or "").lower().strip(); s=S()
    c=conn(); products=c.execute("SELECT * FROM products WHERE active=1").fetchall()
    custom=c.execute("SELECT * FROM replies WHERE active=1").fetchall(); c.close()
    if not s.get("bot_enabled")=="1": return "BOT_OFF"
    for r in custom:
        if r["keyword"].lower() in text: return r["reply"]
    if any(x in text for x in ["হ্যালো","hello","hi","আসসালাম"]): return s["greeting"]
    if any(x in text for x in ["দাম","price","কত টাকা","কত"]):
        if len(products)==1: return f'{products[0]["name"]}-এর দাম {products[0]["price"]:.0f} টাকা।'
        return "আমাদের প্রোডাক্টের দাম জানতে প্রোডাক্টের নাম লিখুন।"
    if any(x in text for x in ["ডেলিভারি","delivery","চার্জ"]):
        if len(products)==1: return f'ডেলিভারি চার্জ {products[0]["delivery"]:.0f} টাকা।'
        return "কোন প্রোডাক্টের ডেলিভারি চার্জ জানতে চান?"
    if any(x in text for x in ["অর্ডার","order","নিব"]):
        return "অর্ডার করতে আপনার নাম, ফোন নম্বর, সম্পূর্ণ ঠিকানা ও প্রোডাক্টের নাম লিখুন।"
    if any(x in text for x in ["স্টক","stock","আছে"]):
        if len(products)==1: return f'বর্তমানে {products[0]["name"]} স্টক আছে: {products[0]["stock"]} টি।'
    return s["fallback"]

@app.route("/login",methods=["GET","POST"])
def login():
    if request.method=="POST":
        if request.form.get("username")==ADMIN_USER and request.form.get("password")==ADMIN_PASS:
            session["admin"]=True; return redirect(url_for("dashboard"))
        flash("ভুল username বা password")
    return render_template("login.html")

@app.get("/logout")
def logout(): session.clear(); return redirect(url_for("login"))

@app.get("/")
@login_required
def dashboard():
    c=conn()
    products=c.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    orders=c.execute("SELECT orders.*,products.name product_name FROM orders LEFT JOIN products ON products.id=orders.product_id ORDER BY orders.id DESC LIMIT 30").fetchall()
    replies=c.execute("SELECT * FROM replies ORDER BY id DESC").fetchall(); c.close()
    return render_template("dashboard.html",s=S(),products=products,orders=orders,replies=replies)

@app.post("/settings")
@login_required
def settings_save():
    c=conn()
    for k in ["shop_name","greeting","fallback"]: c.execute("INSERT INTO settings VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(k,request.form.get(k,"")))
    c.execute("INSERT INTO settings VALUES('bot_enabled',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(request.form.get("bot_enabled","0"),))
    c.commit(); c.close(); return redirect("/")

@app.post("/product/save")
@login_required
def product_save():
    c=conn(); pid=request.form.get("id")
    vals=(request.form["name"],float(request.form["price"]),float(request.form["delivery"]),int(request.form["stock"]),1 if request.form.get("cod") else 0,request.form.get("description",""))
    if pid: c.execute("UPDATE products SET name=?,price=?,delivery=?,stock=?,cod=?,description=? WHERE id=?",(vals+(int(pid),)))
    else: c.execute("INSERT INTO products(name,price,delivery,stock,cod,description) VALUES(?,?,?,?,?,?)",vals)
    c.commit(); c.close(); return redirect("/")

@app.post("/product/delete/<int:pid>")
@login_required
def product_delete(pid):
    c=conn(); c.execute("UPDATE products SET active=0 WHERE id=?",(pid,)); c.commit(); c.close(); return redirect("/")

@app.post("/reply/save")
@login_required
def reply_save():
    c=conn(); c.execute("INSERT INTO replies(keyword,reply) VALUES(?,?)",(request.form["keyword"],request.form["reply"])); c.commit(); c.close(); return redirect("/")

@app.post("/reply/delete/<int:rid>")
@login_required
def reply_delete(rid):
    c=conn(); c.execute("DELETE FROM replies WHERE id=?",(rid,)); c.commit(); c.close(); return redirect("/")

@app.post("/order/status/<int:oid>")
@login_required
def order_status(oid):
    c=conn(); c.execute("UPDATE orders SET status=? WHERE id=?",(request.form["status"],oid)); c.commit(); c.close(); return redirect("/")

@app.post("/webhook")
def webhook():
    # Generic adapter endpoint. Accepts {"message":"..."} and returns {"reply":"..."}.
    data=request.get_json(silent=True) or {}
    return jsonify({"reply":reply_for(data.get("message") or data.get("text",""))})

@app.get("/health")
def health(): return jsonify({"ok":True})

if __name__=="__main__":
    init()
    app.run(host="0.0.0.0",port=int(os.environ.get("PORT","5000")))
