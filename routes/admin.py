from flask import Blueprint, render_template, request, session, redirect, url_for, jsonify
from flask_mail import Message
import random

admin_bp = Blueprint('admin', __name__)

ADMIN_PASSWORD = '4595'

def get_mysql():
    from app import mysql
    return mysql

def get_mail():
    from app import mail
    return mail

@admin_bp.route('/admin', methods=['GET', 'POST'])
def admin():
    if request.method == 'POST':
        data = request.get_json()
        password = data.get('password')
        if password == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            return jsonify({'status': 'success'})
        return jsonify({'status': 'error', 'message': 'Incorrect password.'})
    return render_template('admin.html')

@admin_bp.route('/admin/dashboard')
def admin_dashboard():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin.admin'))
    mysql = get_mysql()
    cur = mysql.connection.cursor()
    cur.execute("SELECT id, full_name, gmail, phone, college_name, position, registered_at FROM users")
    users = cur.fetchall()
    cur.close()
    return render_template('admin_dashboard.html', users=users, total=len(users))

@admin_bp.route('/admin/delete-user/<int:user_id>', methods=['POST'])
def delete_user(user_id):
    if not session.get('admin_logged_in'):
        return jsonify({'status': 'error', 'message': 'Unauthorized'})
    mysql = get_mysql()
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM users WHERE id=%s", (user_id,))
    mysql.connection.commit()
    cur.close()
    return jsonify({'status': 'success', 'message': 'User deleted.'})

@admin_bp.route('/admin/examine-user/<int:user_id>', methods=['POST'])
def examine_user(user_id):
    if not session.get('admin_logged_in'):
        return jsonify({'status': 'error', 'message': 'Unauthorized'})
    mysql = get_mysql()
    mail = get_mail()
    cur = mysql.connection.cursor()
    cur.execute("SELECT gmail, full_name FROM users WHERE id=%s", (user_id,))
    user = cur.fetchone()
    if not user:
        cur.close()
        return jsonify({'status': 'error', 'message': 'User not found.'})
    otp = str(random.randint(100000, 999999))
    cur.execute("DELETE FROM examine_otp WHERE user_id=%s", (user_id,))
    cur.execute("INSERT INTO examine_otp (user_id, otp, is_used) VALUES (%s, %s, 0)", (user_id, otp))
    mysql.connection.commit()
    cur.close()
    msg = Message('Inspection Scheduled - College Inspection System', recipients=[user[0]])
    msg.body = f"""Dear {user[1]},

You have been scheduled for inspection by the admin.

Your Inspection OTP is: {otp}

Please login to the Online College Inspection System, go to your dashboard, select "Yes" when asked if it is your examination time, and enter this OTP to proceed.

Do not share this OTP with anyone.

Regards,
Online College Inspection System"""
    mail.send(msg)
    return jsonify({'status': 'success', 'message': f'Inspection OTP sent to {user[0]}'})

@admin_bp.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    return redirect(url_for('main.index'))