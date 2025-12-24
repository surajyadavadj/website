from flask import Flask, render_template, request, redirect, session
from flask_mail import Mail, Message
import sqlite3
import random

app = Flask(__name__)
app.secret_key = "iotrootics_secret_key"

# ================= EMAIL CONFIG =================
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'surajadj70@gmail.com'
app.config['MAIL_PASSWORD'] = 'wmic hmwf kejp ojwr'

mail = Mail(app)

# ================= DATABASE INIT =================
def init_db():
    conn = sqlite3.connect('students.db')
    c = conn.cursor()

    c.execute('''
        CREATE TABLE IF NOT EXISTS enquiries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT,
            phone TEXT,
            course TEXT
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS admin (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT,
            password TEXT,
            otp TEXT
        )
    ''')

    # Insert default admin if not exists
    c.execute("SELECT * FROM admin WHERE email=?", ("admin@iotrootics.com",))
    if not c.fetchone():
        c.execute(
            "INSERT INTO admin (email, password) VALUES (?, ?)",
            ("admin@iotrootics.com", "iot123")
        )

    conn.commit()
    conn.close()

init_db()

# ================= ROUTES =================

@app.route('/')
def home():
    return render_template('index.html')


@app.route('/contact', methods=['POST'])
def contact():
    name = request.form['name']
    email = request.form['email']
    phone = request.form['phone']
    course = request.form['course']

    conn = sqlite3.connect('students.db')
    c = conn.cursor()
    c.execute(
        "INSERT INTO enquiries (name, email, phone, course) VALUES (?, ?, ?, ?)",
        (name, email, phone, course)
    )
    conn.commit()
    conn.close()

    return render_template('thankyou.html', name=name)


# ================= ADMIN LOGIN =================
@app.route('/admin-login', methods=['GET', 'POST'])
def admin_login():
    error = None

    if request.method == 'POST':
        email = request.form['username']
        password = request.form['password']

        conn = sqlite3.connect('students.db')
        c = conn.cursor()
        c.execute(
            "SELECT * FROM admin WHERE email=? AND password=?",
            (email, password)
        )
        admin = c.fetchone()
        conn.close()

        if admin:
            session['admin_logged_in'] = True
            return redirect('/admin')
        else:
            error = "Invalid credentials"

    return render_template('admin_login.html', error=error)


# ================= ADMIN DASHBOARD =================
@app.route('/admin')
def admin():
    if not session.get('admin_logged_in'):
        return redirect('/admin-login')

    conn = sqlite3.connect('students.db')
    c = conn.cursor()
    c.execute("SELECT * FROM enquiries ORDER BY id DESC")
    data = c.fetchall()
    conn.close()

    return render_template('admin.html', data=data)


# ================= LOGOUT =================
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/admin-login')


# ================= FORGOT PASSWORD =================
@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form['email'].strip()
        otp = str(random.randint(100000, 999999))

        print("OTP GENERATED:", otp)  # DEBUG

        conn = sqlite3.connect('students.db')
        c = conn.cursor()
        c.execute("UPDATE admin SET otp=?", (otp,))
        conn.commit()
        conn.close()

        msg = Message(
            "IoTRootics Password Reset OTP",
            sender=app.config['MAIL_USERNAME'],
            recipients=[email]
        )
        msg.body = f"Your OTP is: {otp}"
        mail.send(msg)

        return redirect('/reset-password')

    return render_template('forgot_password.html')



# ================= RESET PASSWORD =================
@app.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    error = None

    if request.method == 'POST':
        otp = request.form['otp'].strip()
        new_password = request.form['password'].strip()

        print("OTP ENTERED:", otp)  # DEBUG

        conn = sqlite3.connect('students.db')
        c = conn.cursor()
        c.execute("SELECT * FROM admin WHERE otp=?", (otp,))
        admin = c.fetchone()

        if admin:
            c.execute(
                "UPDATE admin SET password=?, otp=NULL",
                (new_password,)
            )
            conn.commit()
            conn.close()
            return redirect('/admin-login')
        else:
            error = "Invalid OTP"

        conn.close()

    return render_template('reset_password.html', error=error)


# ================= MAIN =================
if __name__ == '__main__':
    app.run(debug=True)
