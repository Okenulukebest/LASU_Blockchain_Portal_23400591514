from flask import Flask, render_template, request, redirect, url_for, session
import hashlib, os, qrcode, datetime, json, random, re, time

app = Flask(__name__)
app.secret_key = "lasu_blockchain_23400591514_2FA_FINAL"

CERT_DB_FILE = "lasu_certs.json"
OTP_TTL_SECONDS = 300  # 5 minutes
ALLOWED_EXT = {".pdf", ".png", ".jpg", ".jpeg"}

def generate_sha256(file_path):
    sha256 = hashlib.sha256()
    with open(file_path, 'rb') as f:
        while chunk := f.read(4096):
            sha256.update(chunk)
    return sha256.hexdigest()

def load_db():
    if os.path.exists(CERT_DB_FILE):
        try:
            with open(CERT_DB_FILE, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return {}
    return {}

def save_db(data):
    with open(CERT_DB_FILE, 'w') as f:
        json.dump(data, f, indent=4)

def safe_id(value):
    """Keep only alphanumerics, dash, underscore to avoid path traversal."""
    return re.sub(r'[^A-Za-z0-9_-]', '', value or "")

@app.route('/', methods=['GET', 'POST'])
@app.route('/verify', methods=['GET', 'POST'])
def verify():
    result = None
    status = None
    cert_id_input = ""
    if request.method == 'POST':
        cert_id_input = request.form.get('cert_id', '').strip()
        db = load_db()
        if cert_id_input in db:
            result = db[cert_id_input]
            status = "VALID"
        else:
            status = "INVALID"
            result = {"reason": f"Certificate ID {cert_id_input} not found in LASU Blockchain"}
    return render_template(
        'verify.html',
        result=result,
        status=status,
        cert_id_input=cert_id_input,
        is_logged_in=session.get('admin_logged_in', False),
    )

# FIX 1: Alias routes so sidebar links don't 404
@app.route('/admin_login')
@app.route('/login')
def admin_alias():
    return redirect(url_for('admin'))

@app.route('/register')
def register_alias():
    # No separate register in this project - Admin is created via Admin Login
    return redirect(url_for('admin'))

@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if session.get('admin_logged_in'):
        return redirect(url_for('issue'))

    error = None
    otp_sent = False
    email = ""
    phone = ""

    if request.method == 'POST':
        action = request.form.get('action')
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()

        if action == 'send_otp':
            if not phone or len(phone) < 11 or not phone.isdigit():
                error = "Enter valid 11-digit phone number"
            else:
                otp = str(random.randint(100000, 999999))
                session['pending_otp'] = otp
                session['pending_otp_time'] = time.time()
                session['pending_email'] = email
                session['pending_phone'] = phone

                # OTP ONLY IN TERMINAL - NOT ON PAGE
                print("\n" + "=" * 50)
                print("LASU BLOCKCHAIN OTP ALERT")
                print(f"Phone: {phone}")
                print(f"OTP CODE: {otp}")
                print("Valid for 5 minutes")
                print("=" * 50 + "\n")
                otp_sent = True

        elif action == 'verify_otp':
            user_otp = request.form.get('otp', '').strip()
            real_otp = session.get('pending_otp')
            issued_at = session.get('pending_otp_time', 0)
            phone = session.get('pending_phone', phone)
            email = session.get('pending_email', email)
            otp_sent = True

            if not user_otp:
                error = "Please enter OTP code from terminal"
            elif not real_otp:
                error = "No OTP was requested. Please request one first."
            elif time.time() - issued_at > OTP_TTL_SECONDS:
                session.pop('pending_otp', None)
                session.pop('pending_otp_time', None)
                error = "OTP expired. Please request a new one."
            elif user_otp == real_otp:
                session['admin_logged_in'] = True
                session['admin_phone'] = phone
                session['admin_email'] = email
                session.pop('pending_otp', None)
                session.pop('pending_otp_time', None)
                return redirect(url_for('issue'))
            else:
                error = "Invalid OTP. Check terminal for correct code"

    # FIX 2: Your file is named admin_login.html - must match exactly
    return render_template(
        'admin_login.html',
        error=error,
        otp_sent=otp_sent,
        email=email,
        phone=phone,
        is_logged_in=session.get('admin_logged_in', False),
    )

@app.route('/issue', methods=['GET', 'POST'])
def issue():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        matric = request.form.get('matric', '').strip()
        dept = request.form.get('dept', '').strip()
        file = request.files.get('certificate')

        if not file or file.filename == '':
            return "No file selected", 400

        ext = os.path.splitext(file.filename)[1].lower()
        if ext not in ALLOWED_EXT:
            return f"Unsupported file type: {ext}", 400

        matric_clean = safe_id(matric)
        if not matric_clean:
            return "Invalid matric number", 400

        os.makedirs('uploads', exist_ok=True)
        filepath = os.path.join('uploads', f"{matric_clean}{ext}")
        file.save(filepath)

        sha_hash = generate_sha256(filepath)
        ipfs_hash = "QmXoy9" + sha_hash[:10]
        tx_hash = "0x" + sha_hash[:40]
        cert_id = f"LASU-CERT-{matric_clean}"

        os.makedirs('static/qr', exist_ok=True)
        qr_data = f"https://lasu.edu.ng/verify/{cert_id}|{tx_hash}"
        qr = qrcode.make(qr_data)
        qr_path = f"static/qr/{cert_id}.png"
        qr.save(qr_path)

        db = load_db()
        db[cert_id] = {
            "name": name,
            "matric": matric_clean,
            "dept": dept,
            "sha256": sha_hash,
            "ipfs": ipfs_hash,
            "tx": tx_hash,
            "date": datetime.datetime.now().strftime("%d %B %Y %H:%M UTC"),
            "status": "ACTIVE",
        }
        save_db(db)

        return render_template(
            'issue_success.html',
            cert_id=cert_id,
            sha=sha_hash,
            ipfs=ipfs_hash,
            tx=tx_hash,
            qr=qr_path,
            name=name,
            matric=matric_clean,
            is_logged_in=True,
        )

    return render_template('issue.html', is_logged_in=True)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('verify'))

if __name__ == '__main__':
    app.run(debug=True, port=5000)