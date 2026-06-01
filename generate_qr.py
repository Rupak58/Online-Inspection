import qrcode

qr = qrcode.make("upi://pay?pa=7439593936@ybl&pn=CollegeInspection&am=500&cu=INR")
qr.save("static/qr_code.png")
print("QR code generated successfully!")