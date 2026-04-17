import os
import smtplib
from dotenv import load_dotenv

def check_smtp_connection():
    """
    This script checks the SMTP connection to Gmail using the credentials
    from the .env file.
    """
    print("="*50)
    print("🚀 Starting SMTP Connection Check...")
    print("="*50)

    # Load environment variables from .env file
    load_dotenv()
    sender_email = os.environ.get("SENDER_EMAIL")
    sender_password = os.environ.get("SENDER_PASSWORD")

    print(f"📧 Loaded SENDER_EMAIL: {sender_email}")
    print(f"🔑 Loaded SENDER_PASSWORD: {'*' * len(sender_password) if sender_password else 'Not set'}")

    if not sender_email or not sender_password or "your.email" in sender_email:
        print("\n❌ ERROR: SENDER_EMAIL or SENDER_PASSWORD are not configured correctly in the .env file.")
        print("Please ensure the .env file exists and contains your actual Gmail address and App Password.")
        print("="*50)
        return

    try:
        print("\n🔄 Attempting to connect to smtp.gmail.com:587...")
        server = smtplib.SMTP('smtp.gmail.com', 587)
        print("✅ Connection successful.")

        print("\n🔄 Starting TLS encryption...")
        server.starttls()
        print("✅ TLS encryption started.")

        print("\n🔄 Logging in with the provided credentials...")
        server.login(sender_email, sender_password)
        print("✅ Login successful!")

        server.quit()
        print("\n✅ SMTP connection check completed successfully!")
        print("="*50)

    except smtplib.SMTPAuthenticationError as e:
        print(f"\n❌ SMTP AUTHENTICATION ERROR: {e}")
        print("\nThis usually means your SENDER_EMAIL or SENDER_PASSWORD is incorrect.")
        print("Please double-check your .env file and ensure you are using a valid App Password.")
        print("="*50)
    except Exception as e:
        print(f"\n❌ AN UNEXPECTED ERROR OCCURRED: {e}")
        import traceback
        traceback.print_exc()
        print("\nThis could be a network issue or a problem with your Gmail account settings.")
        print("="*50)

if __name__ == "__main__":
    check_smtp_connection()
