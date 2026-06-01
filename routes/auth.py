from flask import Blueprint, render_template, request, session, redirect, url_for, jsonify
from flask_mysqldb import MySQL
from flask_mail import Mail, Message
import random
import bcrypt

auth_bp = Blueprint('auth', __name__)

def get_mysql():
    from app import mysql
    return mysql

def get_mail():
    from app import mail
    return mail

def send_otp(gmail, otp_type):
    mysql = get_mysql()
    mail = get_mail()
    otp = str(random.randint(100000, 999999))
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM otp_store WHERE gmail=%s AND otp_type=%s", (gmail, otp_type))
    cur.execute("INSERT INTO otp_store (gmail, otp, otp_type) VALUES (%s, %s, %s)", (gmail, otp, otp_type))
    mysql.connection.commit()
    cur.close()
    msg = Message('Your OTP - College Inspection System', recipients=[gmail])
    msg.body = f'Your OTP is: {otp}\nValid for 10 minutes.'
    mail.send(msg)
    return otp

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        data = request.get_json()
        full_name = data.get('full_name')
        gmail = data.get('gmail')
        phone = data.get('phone')
        college_name = data.get('college_name', '').upper()
        position = data.get('position')

        mysql = get_mysql()
        cur = mysql.connection.cursor()

        cur.execute("SELECT * FROM users WHERE gmail=%s", (gmail,))
        if cur.fetchone():
            cur.close()
            return jsonify({'status': 'error', 'message': 'You are already registered. Please login.'})

        cur.execute("SELECT * FROM users WHERE college_name=%s", (college_name,))
        if cur.fetchone():
            cur.close()
            return jsonify({'status': 'error', 'message': 'Someone from your college is already registered.'})

        cur.execute("SELECT * FROM users WHERE phone=%s", (phone,))
        if cur.fetchone():
            cur.close()
            return jsonify({'status': 'error', 'message': 'This phone number is already registered.'})

        cur.close()
        session['reg_data'] = {
            'full_name': full_name,
            'gmail': gmail,
            'phone': phone,
            'college_name': college_name,
            'position': position
        }
        send_otp(gmail, 'registration')
        return jsonify({'status': 'success', 'message': 'OTP sent to your gmail.'})
    return render_template('register.html')

@auth_bp.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    if request.method == 'POST':
        data = request.get_json()
        otp_entered = data.get('otp')
        gmail = session.get('reg_data', {}).get('gmail')
        mysql = get_mysql()
        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM otp_store WHERE gmail=%s AND otp_type='registration' ORDER BY created_at DESC LIMIT 1", (gmail,))
        record = cur.fetchone()
        cur.close()
        if record and record[2] == otp_entered:
            session['otp_verified'] = True
            return jsonify({'status': 'success'})
        return jsonify({'status': 'error', 'message': 'Invalid OTP. Try again.'})
    return render_template('verify_otp.html')

@auth_bp.route('/set-password', methods=['GET', 'POST'])
def set_password():
    if request.method == 'POST':
        data = request.get_json()
        password = data.get('password')
        confirm = data.get('confirm_password')
        if password != confirm:
            return jsonify({'status': 'error', 'message': 'Passwords do not match.'})
        hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        session['hashed_password'] = hashed
        return jsonify({'status': 'success'})
    return render_template('set_password.html')

@auth_bp.route('/payment', methods=['GET', 'POST'])
def payment():
    if request.method == 'POST':
        data = request.get_json()
        payment_method = data.get('payment_method')
        reg_data = session.get('reg_data')
        hashed_password = session.get('hashed_password')
        mysql = get_mysql()
        mail = get_mail()
        cur = mysql.connection.cursor()
        cur.execute("""
            INSERT INTO users (full_name, gmail, phone, college_name, position, password, is_verified)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            reg_data['full_name'], reg_data['gmail'], reg_data['phone'],
            reg_data['college_name'], reg_data['position'], hashed_password, True
        ))
        mysql.connection.commit()
        cur.close()
        msg = Message('Registration Successful - College Inspection System', recipients=[reg_data['gmail']])
        msg.body = f"Congratulations {reg_data['full_name']}!\n\nYou have successfully registered in the Online College Inspection System.\n\nYour Details:\nCollege: {reg_data['college_name']}\nPosition: {reg_data['position']}\n\nThank you."
        mail.send(msg)
        session.clear()
        return jsonify({'status': 'success', 'message': 'Registration complete!'})
    return render_template('payment.html')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data = request.get_json()
        gmail = data.get('gmail')
        password = data.get('password')
        mysql = get_mysql()
        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users WHERE gmail=%s", (gmail,))
        user = cur.fetchone()
        cur.close()
        if not user:
            return jsonify({'status': 'error', 'message': 'Gmail not registered. Please register first.'})
        if not bcrypt.checkpw(password.encode('utf-8'), user[6].encode('utf-8')):
            return jsonify({'status': 'error', 'message': 'Incorrect password.'})
        session['user_id'] = user[0]
        session['user_gmail'] = user[2]
        session['user_name'] = user[1]
        return jsonify({'status': 'success'})
    return render_template('login.html')

@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        data = request.get_json()
        action = data.get('action')
        if action == 'send_otp':
            gmail = data.get('gmail')
            mysql = get_mysql()
            cur = mysql.connection.cursor()
            cur.execute("SELECT * FROM users WHERE gmail=%s", (gmail,))
            user = cur.fetchone()
            cur.close()
            if not user:
                return jsonify({'status': 'error', 'message': 'Gmail not registered.'})
            session['forgot_gmail'] = gmail
            send_otp(gmail, 'forgot_password')
            return jsonify({'status': 'success', 'message': 'OTP sent to your gmail.'})
        elif action == 'verify_otp':
            otp_entered = data.get('otp')
            gmail = session.get('forgot_gmail')
            mysql = get_mysql()
            cur = mysql.connection.cursor()
            cur.execute("SELECT * FROM otp_store WHERE gmail=%s AND otp_type='forgot_password' ORDER BY created_at DESC LIMIT 1", (gmail,))
            record = cur.fetchone()
            cur.close()
            if record and record[2] == otp_entered:
                session['forgot_verified'] = True
                return jsonify({'status': 'success'})
            return jsonify({'status': 'error', 'message': 'Invalid OTP.'})
        elif action == 'update_password':
            password = data.get('password')
            confirm = data.get('confirm_password')
            if password != confirm:
                return jsonify({'status': 'error', 'message': 'Passwords do not match.'})
            gmail = session.get('forgot_gmail')
            hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            mysql = get_mysql()
            cur = mysql.connection.cursor()
            cur.execute("UPDATE users SET password=%s WHERE gmail=%s", (hashed, gmail))
            mysql.connection.commit()
            cur.close()
            session.pop('forgot_gmail', None)
            session.pop('forgot_verified', None)
            return jsonify({'status': 'success', 'message': 'Password updated successfully.'})
    return render_template('forgot_password.html')

@auth_bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('main.index'))