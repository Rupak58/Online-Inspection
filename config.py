import os

class Config:
    SECRET_KEY = 'your_secret_key_here'
    
    # MySQL config
    MYSQL_HOST = 'localhost'
    MYSQL_USER = 'root'
    MYSQL_PASSWORD = 'pass123'  # your mysql password
    MYSQL_DB = 'college_inspection'
    
    # Mail config
    MAIL_SERVER = 'smtp.gmail.com'
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = 'rupakpurkait62@gmail.com'      # your gmail
    MAIL_PASSWORD = 'stsl yuhl poio gxeh'     # gmail app password
    MAIL_DEFAULT_SENDER = 'your_gmail@gmail.com'
    
    # Upload config
    UPLOAD_FOLDER = os.path.join('static', 'uploads')
    MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 100MB max