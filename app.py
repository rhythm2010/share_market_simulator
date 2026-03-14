from flask import Flask, render_template, request, redirect, session, jsonify
import sqlite3
import yfinance as yf

app = Flask(__name__)
app.secret_key="secret123"

STARTING_BALANCE=100000


# ---------- DB ----------
def init_db():
    conn=sqlite3.connect("simulator.db")
    c=conn.cursor()

    c.execute("""CREATE TABLE IF NOT EXISTS users(
    username TEXT,password TEXT,balance REAL)""")

    c.execute("""CREATE TABLE IF NOT EXISTS portfolio(
    username TEXT,symbol TEXT,quantity INTEGER,avg_price REAL)""")

    conn.commit()
    conn.close()

init_db()


# ---------- STOCK LIST ----------
stocks={
"TCS":"TCS.NS","RELIANCE":"RELIANCE.NS","INFY":"INFY.NS",
"NESTLE":"NESTLEIND.NS","SUZLON":"SUZLON.NS","HDFCBANK":"HDFCBANK.NS"
}


# ---------- AUTOCOMPLETE ----------
@app.route("/search_suggestions")
def suggestions():
    q=request.args.get("q","").upper()
    return jsonify([k for k in stocks if q in k])


# ================= DASHBOARD =================
@app.route("/",methods=["GET","POST"])
def dashboard():

    if "username" not in session:
        return redirect("/login")

    price=None
    symbol=None
    fundamentals={}
    gainers=[]
    chart_labels=[]
    chart_prices=[]

    # 🔥 TOP GAINERS (ALWAYS)
    for s in ["RELIANCE.NS","TCS.NS","INFY.NS"]:
        try:
            st=yf.Ticker(s)
            d=st.history(period="2d")
            change=round(((d["Close"].iloc[-1]-d["Close"].iloc[-2])/d["Close"].iloc[-2])*100,2)
            gainers.append({"symbol":s.replace(".NS",""),"change":change})
        except: pass


    # 🔎 SEARCH
    if request.method=="POST":

        user=request.form["symbol"].upper()
        symbol=stocks.get(user,user+".NS")

        try:
            stock=yf.Ticker(symbol)

            data=stock.history(period="1d")
            if not data.empty:
                price=round(data["Close"].iloc[-1],2)

            info=stock.info
            fundamentals={
            "market_cap":info.get("marketCap"),
            "pe":info.get("trailingPE"),
            "eps":info.get("trailingEps"),
            "high52":info.get("fiftyTwoWeekHigh"),
            "low52":info.get("fiftyTwoWeekLow")
            }

            # 📊 chart data
            chart=stock.history(period="3mo")
            chart_labels=chart.index.strftime("%d %b").tolist()
            chart_prices=chart["Close"].round(2).tolist()

        except: pass


    conn=sqlite3.connect("simulator.db")
    c=conn.cursor()
    c.execute("SELECT balance FROM users WHERE username=?",(session["username"],))
    balance=c.fetchone()[0]
    conn.close()

    return render_template("dashboard.html",
                           price=price,symbol=symbol,
                           balance=balance,
                           fundamentals=fundamentals,
                           gainers=gainers,
                           chart_labels=chart_labels,
                           chart_prices=chart_prices)


# ================= BUY =================
@app.route("/buy",methods=["POST"])
def buy():

    symbol=request.form["symbol"]
    qty=int(request.form["quantity"])

    stock=yf.Ticker(symbol)
    price=round(stock.history(period="1d")["Close"].iloc[-1],2)

    conn=sqlite3.connect("simulator.db")
    c=conn.cursor()

    c.execute("SELECT balance FROM users WHERE username=?",(session["username"],))
    bal=c.fetchone()[0]

    if bal>=price*qty:

        c.execute("UPDATE users SET balance=? WHERE username=?",(bal-price*qty,session["username"]))

        c.execute("SELECT quantity,avg_price FROM portfolio WHERE username=? AND symbol=?",
                  (session["username"],symbol))
        existing=c.fetchone()

        if existing:
            new_qty=existing[0]+qty
            new_avg=((existing[0]*existing[1])+(qty*price))/new_qty
            c.execute("UPDATE portfolio SET quantity=?,avg_price=? WHERE username=? AND symbol=?",
                      (new_qty,new_avg,session["username"],symbol))
        else:
            c.execute("INSERT INTO portfolio VALUES (?,?,?,?)",(session["username"],symbol,qty,price))

    conn.commit()
    conn.close()

    return redirect("/")


# ================= PORTFOLIO =================
@app.route("/portfolio")
def portfolio():

    conn=sqlite3.connect("simulator.db")
    c=conn.cursor()

    c.execute("SELECT symbol,quantity,avg_price FROM portfolio WHERE username=?",(session["username"],))
    rows=c.fetchall()

    portfolio=[]
    total_pl=0

    for sym,qty,avg in rows:
        stock=yf.Ticker(sym)
        price=round(stock.history(period="1d")["Close"].iloc[-1],2)

        pl=(price-avg)*qty
        total_pl+=pl

        portfolio.append({"symbol":sym,"qty":qty,"price":price,"pl":round(pl,2)})

    conn.close()

    return render_template("portfolio.html",portfolio=portfolio,total_pl=round(total_pl,2))


# ================= LOGIN =================
@app.route("/login",methods=["GET","POST"])
def login():

    if request.method=="POST":
        u=request.form["username"]
        p=request.form["password"]

        conn=sqlite3.connect("simulator.db")
        c=conn.cursor()

        c.execute("SELECT * FROM users WHERE username=? AND password=?",(u,p))
        user=c.fetchone()

        if not user:
            c.execute("INSERT INTO users VALUES (?,?,?)",(u,p,STARTING_BALANCE))

        conn.commit()
        conn.close()

        session["username"]=u
        return redirect("/")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


if __name__=="__main__":
    app.run(debug=True)
