import smtplib
import threading
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

# Configure your SMTP details here (e.g., Gmail App Password)
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SENDER_EMAIL = "your_academy_email@gmail.com"
SENDER_APP_PASSWORD = "your_16_digit_app_password"
ENABLE_LIVE_EMAIL = False  # Set True after adding valid Gmail App Password


def _send_async(to_email, subject, body):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    # Log every notification locally for audit/offline testing
    with open("email_logs.txt", "a", encoding="utf-8") as f:
        f.write(f"[{timestamp}] TO: {to_email} | SUBJECT: {subject}\n{body}\n{'-'*50}\n")

    if not ENABLE_LIVE_EMAIL:
        return

    try:
        msg = MIMEMultipart()
        msg["From"] = f"Lagviora Academy <{SENDER_EMAIL}>"
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))

        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(SENDER_EMAIL, SENDER_APP_PASSWORD)
        server.send_message(msg)
        server.quit()
    except Exception as e:
        with open("email_logs.txt", "a", encoding="utf-8") as f:
            f.write(f"[SMTP ERROR] {e}\n")


def send_otp_email(to_email, name, otp):
    subject = "Lagviora Academy LMS - Login OTP Verification"
    body = (
        f"Hello {name},\n\n"
        f"Your 6-digit OTP for Lagviora Academy LMS login is: {otp}\n"
        f"Do not share this OTP with anyone.\n\n"
        f"Regards,\nLagviora Academy Team"
    )
    threading.Thread(target=_send_async, args=(to_email, subject, body), daemon=True).start()


def send_credentials_email(to_email, name, user_code, role, password, status_text):
    subject = "Lagviora Academy LMS - Account Access & Credentials"
    body = (
        f"Hello {name},\n\n"
        f"Your Lagviora Academy LMS account status has been updated by Admin.\n\n"
        f"Role: {role.upper()}\n"
        f"User ID: {user_code} (or {to_email})\n"
        f"Assigned Password: {password}\n"
        f"Access Status: {status_text}\n\n"
        f"Login using your User ID, Password, and Registered Mobile OTP.\n\n"
        f"Regards,\nLagviora Academy Admin"
    )
    threading.Thread(target=_send_async, args=(to_email, subject, body), daemon=True).start()


def send_class_notification(to_emails, topic, platform, link, class_date):
    subject = f"Live Class Alert: {topic} ({platform})"
    body = (
        f"Dear Student,\n\n"
        f"A new live class has been scheduled on Lagviora Academy LMS:\n"
        f"Topic: {topic}\n"
        f"Platform: {platform}\n"
        f"Date: {class_date}\n"
        f"Join Link: {link}\n\n"
        f"Regards,\nLagviora Academy"
    )
    for email in to_emails:
        threading.Thread(target=_send_async, args=(email, subject, body), daemon=True).start()


def send_certificate_email(to_email, name, cert_code, percentage):
    subject = "Congratulations! Lagviora Academy Certificate Issued"
    body = (
        f"Dear {name},\n\n"
        f"Congratulations on scoring {percentage}% in your assessment and completing your requirements!\n"
        f"Your Certificate ID is: {cert_code}\n"
        f"You can now download/print your certificate directly from your Student Portal.\n\n"
        f"Regards,\nLagviora Academy"
    )
    threading.Thread(target=_send_async, args=(to_email, subject, body), daemon=True).start()