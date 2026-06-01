from flask import Flask
from flask_mysqldb import MySQL
from flask_mail import Mail
from flask_session import Session
from config import Config
import os

app = Flask(__name__)
app.config.from_object(Config)

mysql = MySQL(app)
mail = Mail(app)

# Session config
app.config['SESSION_TYPE'] = 'filesystem'
Session(app)

# Import routes
from routes.auth import auth_bp
from routes.admin import admin_bp
from routes.main import main_bp
from routes.user import user_bp

app.register_blueprint(auth_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(main_bp)
app.register_blueprint(user_bp)

if __name__ == '__main__':
    app.run(debug=True)