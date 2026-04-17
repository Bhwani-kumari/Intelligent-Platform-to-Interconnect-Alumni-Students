import json
import os
import threading
import uuid
import datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import time

from flask import Blueprint, request, jsonify

from utils import load_alumni, get_smtp_credentials, save_request, get_requests_by_student
from database import alumni_col, requests_col, client

communication_bp = Blueprint('communication', __name__)

# Helper function to send emails in a background thread
def _send_emails_in_background(
    filtered_alumni,
    student_name,
    student_email,
    registration_number,
    college_name,
    domain_selected, # Renamed to avoid conflict with local 'domain' variable
    skills,
    custom_message,
    send_to_all,
    sender_email,
    sender_password,
    smtp_server,
    smtp_port,
    base_url
):
    print(f"📧 Starting background email sending for {len(filtered_alumni)} alumni...")

    # Email subject and body (English only - frontend will translate if needed)
    subject = f"New Student Connection - {student_name} wants to connect"
    
    skills_str = ', '.join(skills) if isinstance(skills, list) else str(skills)
    
    html_body = """...""" # Omitted for brevity
    
    emails_sent = 0
    emails_failed = 0

    for alumni in filtered_alumni:
        alumni_email = alumni.get("Email") or alumni.get("email")
        alumni_name = alumni.get('Name') or alumni.get('name') or 'Alumni'
        alumni_domain = alumni.get('Domain') or alumni.get('domain') or 'N/A'

        if alumni_email and "@" in str(alumni_email):
            try:
                # Generate Request ID and Tracking Link
                request_id = str(uuid.uuid4())
                accept_link = f"{base_url}accept-request/{request_id}"
                
                # Save Request Status
                request_record = {
                    "request_id": request_id,
                    "student_email": student_email,
                    "student_name": student_name,
                    "alumni_email": alumni_email,
                    "alumni_name": alumni_name,
                    "domain": alumni_domain,
                    "status": "Pending",
                    "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
                save_request(request_record)

                # Custom HTML Body for this specific alumni
                current_html_body = f"""
                <html>
                <head>
                    <style>
                        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #e0e0e0; border-radius: 10px; }}
                        .header {{ background-color: #007bff; color: white; padding: 15px; border-radius: 10px 10px 0 0; text-align: center; }}
                        .content {{ padding: 20px; }}
                        .student-info {{ background-color: #f8f9fa; padding: 15px; border-radius: 5px; margin: 15px 0; }}
                        .custom-message {{ background-color: #fff3cd; padding: 15px; border-left: 4px solid #ffc107; margin: 15px 0; }}
                        .button {{ display: inline-block; padding: 12px 24px; background-color: #28a745; color: white; text-decoration: none; border-radius: 5px; font-weight: bold; }}
                        .footer {{ margin-top: 20px; padding-top: 15px; border-top: 1px solid #e0e0e0; font-size: 12px; color: #666; }}
                    </style>
                </head>
                <body>
                    <div class="container">
                        <div class="header">
                            <h2>🎓 New Student Connection Request</h2>
                        </div>
                        <div class="content">
                            <p>Dear <strong>{alumni_name}</strong>,</p>
                            
                            <p>A current student from your college is looking to connect with alumni in your domain. Here are their details:</p>
                            
                            <div class="student-info">
                                <h3>👨‍🎓 Student Information</h3>
                                <p><strong>Name:</strong> {student_name}</p>
                                <p><strong>Email:</strong> {student_email}</p>
                                <p><strong>Registration Number:</strong> {registration_number}</p>
                                <p><strong>College:</strong> {college_name}</p>
                                <p><strong>Domain:</strong> {domain_selected}</p>
                                <p><strong>Skills:</strong> {skills_str}</p>
                            </div>
                            
                            {f'<div class="custom-message"><h3>💬 Personal Message</h3><p>{custom_message}</p></div>' if custom_message.strip() else ''}
                            
                            <div style="text-align: center; margin: 30px 0;">
                                <a href="{accept_link}" class="button" style="display: inline-block; padding: 12px 24px; background-color: #28a745; color: white; text-decoration: none; border-radius: 5px; font-weight: bold;">✅ Accept Connection</a>
                            </div>
                            
                            <p>This student is interested in connecting with alumni in the <strong>{domain_selected}</strong> domain. They believe their skills and background could benefit from guidance and networking opportunities.</p>
                            
                            <p>You can reply directly to this email or use the alumni portal to connect.</p>
                            
                            <p>Best regards,<br>Alumni Portal Team</p>
                        </div>
                        <div class="footer">
                            <p>This email was sent from the Alumni Portal. If you have any questions, please contact support.</p>
                        </div>
                    </div>
                </body>
                </html>
                """

                msg = MIMEMultipart()
                # Set From as "Student Name via Portal" and Reply-To as Student's Email
                msg['From'] = f"{student_name} via Alumni Portal <{sender_email}>"
                msg['To'] = alumni_email
                msg['Reply-To'] = student_email
                msg['Subject'] = subject
                msg.attach(MIMEText(current_html_body, 'html'))
                
                server = smtplib.SMTP(smtp_server, smtp_port, timeout=30)
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(sender_email, sender_password)
                server.sendmail(sender_email, alumni_email, msg.as_string())
                server.quit()
                emails_sent += 1
                
                # Add a small delay to prevent Gmail from blocking (Rate Limiting)
                time.sleep(1)

            except Exception as e:
                emails_failed += 1
                print(f"❌ Background email failed for {alumni_email}: {e}")
    
    print(f"📧 Background email sending complete. Sent: {emails_sent}, Failed: {emails_failed}")


@communication_bp.route("/send-emails-to-alumni", methods=["POST"])
def send_emails_to_alumni():
    alumni_data = []
    
    if client and alumni_col is not None:
        try:
            alumni_data = list(alumni_col.find({}, {"_id": 0}))
        except Exception as e:
            print(f"Error reading from MongoDB: {e}")
    
    if not alumni_data:
        alumni_data = load_alumni()
    
    if not alumni_data:
        return jsonify({"error": "No alumni found in dataset"}), 404
    
    student_data = request.json or {}
    student_name = student_data.get("studentName", "Student")
    student_email = student_data.get("email", "")
    registration_number = student_data.get("registrationNumber", "N/A")
    college_name = student_data.get("collegeName", "N/A")
    
    if not student_email:
        return jsonify({"error": "Student Email is required to send requests."}), 400
        
    domain = student_data.get("domain", "")
    skills = student_data.get("skills", [])
    custom_message = student_data.get("customMessage", "")
    send_to_all = student_data.get("sendToAll", False)
    
    if send_to_all:
        filtered_alumni = alumni_data
    else:
        if not domain:
            return jsonify({"error": "Domain is required. Please select a domain."} ), 400
        
        domain_lower = domain.lower().strip()
        filtered_alumni = [
            alumni for alumni in alumni_data 
            if domain_lower in str(alumni.get("Domain") or alumni.get("domain") or "").lower()
        ]
        
        if not filtered_alumni:
            return jsonify({
                "success": False,
                "message": f"No alumni students found for domain '{domain}'."
            }), 404
    
    smtp_server = "smtp.gmail.com"
    smtp_port = 587
    sender_email, sender_password = get_smtp_credentials()

    if not sender_email or not sender_password or "your_email" in sender_email:
        return jsonify({
            "error": "Email server is not configured. Please check your .env file for SENDER_EMAIL and SENDER_PASSWORD.",
        }), 500
    
    email_thread = threading.Thread(
        target=_send_emails_in_background,
        args=(
            filtered_alumni, student_name, student_email, registration_number,
            college_name, domain, skills, custom_message, send_to_all,
            sender_email, sender_password, smtp_server, smtp_port, request.host_url
        ),
    )
    email_thread.daemon = True
    email_thread.start()

    return jsonify({
        "success": True,
        "message": f"Emails are being sent to {len(filtered_alumni)} alumni for domain '{domain}' in the background.",
        "emails_sent": len(filtered_alumni),
        "selected_domain": domain,
        "total_alumni_in_dataset": len(alumni_data),
        "matching_alumni_count": len(filtered_alumni),
        "emails_failed": 0
    })

@communication_bp.route("/accept-request/<request_id>")
def accept_request(request_id):
    req = None
    if client and requests_col is not None:
        req = requests_col.find_one({"request_id": request_id})
    
    if not req:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        requests_file = os.path.join(base_dir, "requests.json")
        if os.path.exists(requests_file):
            with open(requests_file, encoding='utf-8') as f:
                all_reqs = json.load(f)
                req = next((r for r in all_reqs if r.get("request_id") == request_id), None)
    
    if not req:
        return "<h1>Request not found or expired.</h1>"

    req['status'] = "Accepted"
    
    if client and requests_col is not None:
        requests_col.update_one({"request_id": request_id}, {"$set": {"status": "Accepted"}})
    
    save_request(req)

    student_email = req.get('student_email')
    student_name = req.get('student_name')
    
    return f"""
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; text-align: center; padding: 50px; background-color: #f8f9fa; }}
            .container {{ max-width: 600px; margin: 0 auto; background: white; padding: 40px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
            .success-icon {{ font-size: 60px; color: #28a745; margin-bottom: 20px; }}
            h1 {{ color: #28a745; margin-bottom: 20px; }}
            p {{ color: #666; line-height: 1.6; }}
            .details {{ background: #f8f9fa; padding: 20px; border-radius: 5px; margin: 20px 0; text-align: left; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="success-icon">✅</div>
            <h1>Connection Request Accepted!</h1>
            <p>Thank you for accepting the connection request from <strong>{student_name}</strong>.</p>
            
            <div class="details">
                <p><strong>Student Email:</strong> {student_email}</p>
                <p><strong>Request ID:</strong> {request_id}</p>
                <p><strong>Status:</strong> Accepted</p>
            </div>
            
            <p>You can now reach out to the student directly via email or through the alumni portal chat system.</p>
            
            <p><em>Alumni Portal Team</em></p>
        </div>
    </body>
    </html>
    """

@communication_bp.route("/get-email-status", methods=["POST"])
def get_email_status():
    data = request.json
    student_email = data.get("student_email")
    
    if not student_email:
        return jsonify({"requests": []})
        
    requests = get_requests_by_student(student_email)
    
    formatted_requests = [{
        "request_id": r.get("request_id"),
        "Name": r.get("alumni_name"),
        "Email": r.get("alumni_email"),
        "Domain": r.get("domain"),
        "Status": r.get("status", "Pending")
    } for r in requests]
        
    return jsonify({"requests": formatted_requests})

@communication_bp.route("/send-chat-notification", methods=["POST"])
def send_chat_notification():
    data = request.json
    recipient_email = data.get("recipient_email")
    sender_email = data.get("sender_email")
    message_content = data.get("message")
    sender_name = data.get("sender_name", "A Student")

    if not recipient_email or not message_content:
        return jsonify({"success": False, "message": "Missing details"}), 400

    sender_sys_email, sender_sys_password = get_smtp_credentials()
    
    reply_link = f"{request.host_url}profile-detail?email={sender_email}&open_chat=true"

    subject = f"New Message from {sender_name}"
    html_body = f"""
    <html>
    <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
        <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #e0e0e0; border-radius: 10px;">
            <h2 style="color: #007bff;">New Message Received</h2>
            <p>Hello,</p>
            <p>You have received a new message from <strong>{sender_name}</strong> on the Alumni Portal.</p>
            
            <div style="background-color: #f9f9f9; padding: 15px; border-left: 4px solid #007bff; margin: 20px 0;">
                <p style="margin: 0; font-style: italic;">"{message_content}"</p>
            </div>
            
            <p>Click the button below to reply directly:</p>
            <a href="{reply_link}" style="display: inline-block; padding: 12px 24px; background-color: #007bff; color: white; text-decoration: none; border-radius: 5px; font-weight: bold;">Reply Now</a>
            
            <p style="margin-top: 20px; font-size: 12px; color: #888;">If the button doesn't work, copy and paste this link:<br>{reply_link}</p>
        </div>
    </body>
    </html>
    """

    try:
        msg = MIMEMultipart()
        msg['From'] = sender_sys_email
        msg['To'] = recipient_email
        msg['Subject'] = subject
        msg.attach(MIMEText(html_body, 'html'))

        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender_sys_email, sender_sys_password)
        server.sendmail(sender_sys_email, recipient_email, msg.as_string())
        server.quit()
        return jsonify({"success": True, "message": "Notification sent"})
    except Exception as e:
        print(f"Error sending chat notification: {e}")
        return jsonify({"success": False, "message": str(e)}), 500