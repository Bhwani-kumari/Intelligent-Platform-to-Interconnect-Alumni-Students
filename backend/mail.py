import smtplib
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

sender_email = os.getenv("SENDER_EMAIL")
app_password = os.getenv("SENDER_PASSWORD")

if sender_email and app_password:
    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.starttls()
    server.login(sender_email, app_password)
    server.sendmail(
        sender_email,
        "receiver@gmail.com",
        "Subject: SMTP Test\n\nHello! SMTP is working."
    )
    server.quit()
    print("Email sent successfully!")
else:
    print("Please configure SENDER_EMAIL and SENDER_PASSWORD in .env file.")