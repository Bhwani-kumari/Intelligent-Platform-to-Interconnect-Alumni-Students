from flask import Flask
from flask_cors import CORS
import smtplib

# Local imports
from database import client # To check if db is connected
from utils import get_smtp_credentials
from view_routes import views_bp
from auth_routes import auth_bp
from matching_routes import matching_bp
from communication_routes import communication_bp
from profile_routes import profiles_bp
from job_routes import job_bp
from ai_search_routes import ai_search_bp

app = Flask(__name__, template_folder='../frontend/templates', static_folder='../frontend/static')
CORS(app)

app.register_blueprint(views_bp)
app.register_blueprint(auth_bp)
app.register_blueprint(matching_bp)
app.register_blueprint(communication_bp)
app.register_blueprint(profiles_bp)
app.register_blueprint(job_bp)
app.register_blueprint(ai_search_bp)

@app.route('/check-smtp')
def check_smtp():
    output = []
    output.append("<h1>SMTP Connection Check</h1>")
    output.append("="*50)
    output.append("🚀 Starting SMTP Connection Check...")
    output.append("="*50)

    sender_email, sender_password = get_smtp_credentials()

    output.append(f"📧 Loaded SENDER_EMAIL: {sender_email}")
    output.append(f"🔑 Loaded SENDER_PASSWORD: {'*' * len(sender_password) if sender_password else 'Not set'}")

    if not sender_email or not sender_password or "your.email" in sender_email:
        output.append("\n❌ ERROR: SENDER_EMAIL or SENDER_PASSWORD are not configured correctly in the .env file.")
        output.append("Please ensure the .env file exists and contains your actual Gmail address and App Password.")
        output.append("="*50)
        return "<br>".join(output)

    try:
        output.append("\n🔄 Attempting to connect to smtp.gmail.com:587...")
        server = smtplib.SMTP('smtp.gmail.com', 587)
        output.append("✅ Connection successful.")

        output.append("\n🔄 Starting TLS encryption...")
        server.starttls()
        output.append("✅ TLS encryption started.")

        output.append("\n🔄 Logging in with the provided credentials...")
        server.login(sender_email, sender_password)
        output.append("✅ Login successful!")

        server.quit()
        output.append("\n✅ SMTP connection check completed successfully!")
        output.append("="*50)

    except smtplib.SMTPAuthenticationError as e:
        output.append(f"\n❌ SMTP AUTHENTICATION ERROR: {e}")
        output.append("\nThis usually means your SENDER_EMAIL or SENDER_PASSWORD is incorrect.")
        output.append("Please double-check your .env file and ensure you are using a valid App Password.")
        output.append("="*50)
    except Exception as e:
        output.append(f"\n❌ AN UNEXPECTED ERROR OCCURRED: {e}")
        import traceback
        output.append(f"<pre>{traceback.format_exc()}</pre>")
        output.append("\nThis could be a network issue or a problem with your Gmail account settings.")
        output.append("="*50)
    
    return f"<html><body><pre>{'<br>'.join(output)}</pre></body></html>"

@app.route('/check-db')
def check_db():
    try:
        # Check if client is initialized
        if client is None:
             return "<h1>❌ MongoDB Client is NOT initialized. Check terminal logs.</h1>", 500
        
        # Try a simple command to verify connection
        client.admin.command('ping')
        return "<h1>✅ MongoDB Connection is ACTIVE and WORKING!</h1>"
    except Exception as e:
        return f"<h1>❌ MongoDB Connection Failed: {str(e)}</h1>", 500

if __name__ == "__main__":
    print("📍 Server URL: http://localhost:5001")
    print("📍 Login Page: http://localhost:5001/")
    print("📍 Dashboard: http://localhost:5001/dashboard")
    
    app.run(debug=True, host='0.0.0.0', port=5001)