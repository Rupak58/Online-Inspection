from flask import Blueprint, render_template, request, session, redirect, url_for, jsonify
import os
from werkzeug.utils import secure_filename

user_bp = Blueprint('user', __name__)

ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'txt', 'png', 'jpg', 'jpeg', 'xls', 'xlsx'}

def get_mysql():
    from app import mysql
    return mysql

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@user_bp.route('/dashboard')
def dashboard():
    if not session.get('user_id'):
        return redirect(url_for('auth.login'))
    return render_template('dashboard.html', user_name=session.get('user_name'))

@user_bp.route('/verify-examine-otp', methods=['POST'])
def verify_examine_otp():
    if not session.get('user_id'):
        return jsonify({'status': 'error', 'message': 'Not logged in.'})
    data = request.get_json()
    otp_entered = data.get('otp')
    user_id = session.get('user_id')
    mysql = get_mysql()
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM examine_otp WHERE user_id=%s AND is_used=0 ORDER BY created_at DESC LIMIT 1", (user_id,))
    record = cur.fetchone()
    if record and record[2] == otp_entered:
        cur.execute("UPDATE examine_otp SET is_used=1 WHERE id=%s", (record[0],))
        mysql.connection.commit()
        cur.close()
        session['examine_verified'] = True
        return jsonify({'status': 'success'})
    cur.close()
    return jsonify({'status': 'error', 'message': 'Invalid OTP.'})

@user_bp.route('/examine')
def examine():
    if not session.get('user_id') or not session.get('examine_verified'):
        return redirect(url_for('user.dashboard'))
    return render_template('examine.html')

@user_bp.route('/upload-docs', methods=['POST'])
def upload_docs():
    if not session.get('user_id'):
        return jsonify({'status': 'error', 'message': 'Not logged in.'})
    files = request.files.getlist('files')
    category = request.form.get('category', 'general')
    subcategory = request.form.get('subcategory', 'general')
    if not files or files[0].filename == '':
        return jsonify({'status': 'error', 'message': 'No file selected.'})
    uploaded = []
    for file in files:
        if not allowed_file(file.filename):
            return jsonify({'status': 'error', 'message': f'{file.filename} type not allowed.'})
        filename = secure_filename(file.filename)
        folder = os.path.join('static', 'uploads', 'documents', category, subcategory)
        os.makedirs(folder, exist_ok=True)
        file.save(os.path.join(folder, filename))
        uploaded.append(filename)
    return jsonify({'status': 'success', 'message': f'{len(uploaded)} file(s) uploaded.', 'files': uploaded})

@user_bp.route('/submit-section', methods=['POST'])
def submit_section():
    if not session.get('user_id'):
        return jsonify({'status': 'error', 'message': 'Not logged in.'})
    data = request.get_json()
    section = data.get('section')
    user_id = session.get('user_id')
    mysql = get_mysql()
    cur = mysql.connection.cursor()
    cur.execute("SELECT id FROM section_submissions WHERE user_id=%s AND section=%s", (user_id, section))
    existing = cur.fetchone()
    if not existing:
        cur.execute("INSERT INTO section_submissions (user_id, section) VALUES (%s, %s)", (user_id, section))
        mysql.connection.commit()
    cur.close()
    return jsonify({'status': 'success'})

@user_bp.route('/check-submissions')
def check_submissions():
    if not session.get('user_id'):
        return jsonify({'status': 'error'})
    user_id = session.get('user_id')
    mysql = get_mysql()
    cur = mysql.connection.cursor()
    cur.execute("SELECT section FROM section_submissions WHERE user_id=%s", (user_id,))
    rows = cur.fetchall()
    cur.close()
    submitted = [r[0] for r in rows]
    return jsonify({'status': 'success', 'submitted': submitted})

@user_bp.route('/previous-record')
def previous_record():
    if not session.get('user_id'):
        return redirect(url_for('auth.login'))
    return render_template('previous_record.html')