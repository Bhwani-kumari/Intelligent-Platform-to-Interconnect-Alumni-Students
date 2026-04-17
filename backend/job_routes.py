import json
import os
import time
import threading
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from flask import Blueprint, request, jsonify
from database import job_col, student_col, client
from utils import get_smtp_credentials, otp_storage, generate_otp, send_email_otp
from bson.objectid import ObjectId

job_bp = Blueprint('jobs', __name__)

def send_job_email_background(job_data):
    """Sends email notification to all students about the new job."""
    try:
        sender_email, sender_password = get_smtp_credentials()
        if not sender_email or not sender_password or "your_email" in sender_email:
            return

        # Fetch all registered emails
        users = list(student_col.find({}, {"Email": 1, "email": 1, "_id": 0}))
        bcc_list = [u.get("Email") or u.get("email") for u in users if (u.get("Email") or u.get("email"))]
        
        # Filter valid emails
        bcc_list = [e for e in bcc_list if "@" in str(e)]

        if not bcc_list:
            return

        msg = MIMEMultipart()
        msg['From'] = f"Alumni Portal Job Alert <{sender_email}>"
        msg['To'] = sender_email # Send to self
        msg['Subject'] = f"🆕 New Opportunity: {job_data.get('jobTitle')} at {job_data.get('company')}"

        html_body = f"""
        <div style="font-family: Arial, sans-serif; padding: 20px; border: 1px solid #eee; border-radius: 10px;">
          <h2 style="color: #f5067d;">🚀 New Job/Internship Posted!</h2>
          <p><strong>Role:</strong> {job_data.get('jobTitle')}</p>
          <p><strong>Company:</strong> {job_data.get('company')}</p>
          <p><strong>Location:</strong> {job_data.get('location')}</p>
          <p><strong>Type:</strong> {job_data.get('jobType')}</p>
          <p><strong>Deadline:</strong> {job_data.get('lastDate')}</p>
          <hr style="border: 0; border-top: 1px solid #eee; margin: 20px 0;">
          <p><strong>Description:</strong><br>{job_data.get('description')}</p>
          <br>
          <a href="{job_data.get('applyLink')}" style="background-color: #f5067d; color: white; padding: 12px 20px; text-decoration: none; border-radius: 5px; font-weight: bold;">Apply Now</a>
          <p style="margin-top: 30px; font-size: 12px; color: #888;">You are receiving this because you are registered on the Alumni Portal.</p>
        </div>
        """
        msg.attach(MIMEText(html_body, 'html'))

        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, bcc_list, msg.as_string())
        server.quit()
        print(f"✅ Job notification sent to {len(bcc_list)} users.")
    except Exception as e:
        print(f"❌ Error sending job emails: {e}")

@job_bp.route("/post-job", methods=["POST"])
def post_job():
    try:
        if client is None or job_col is None:
            return jsonify({"success": False, "message": "Database not connected"}), 503

        data = request.json
        if not data:
            return jsonify({"success": False, "message": "Invalid data"}), 400
        
        # Lookup poster name if not provided
        if not data.get("posterName"):
            poster_email = data.get("email")
            if poster_email and student_col is not None:
                poster = student_col.find_one({"Email": poster_email})
                if poster:
                    data['posterName'] = poster.get("fullName") or poster.get("Name")
        
        data['postedAt'] = datetime.now().isoformat()
        
        job_col.insert_one(data)
        
        # Send emails in background
        threading.Thread(target=send_job_email_background, args=(data,)).start()
            
        return jsonify({"success": True, "message": "Job posted successfully"})
    except Exception as e:
        print(f"Error posting job: {e}")
        return jsonify({"success": False, "message": str(e)}), 500

@job_bp.route("/send-job-otp", methods=["POST"])
def send_job_otp():
    try:
        data = request.json
        job_id = data.get("job_id")
        
        if not job_id:
            return jsonify({"success": False, "message": "Job ID is required"}), 400
            
        job = job_col.find_one({"_id": ObjectId(job_id)})
        if not job:
            return jsonify({"success": False, "message": "Job not found"}), 404
            
        email = job.get("email")
        if not email:
            return jsonify({"success": False, "message": "No email associated with this job post."}), 400
            
        # Generate and send OTP
        otp = generate_otp()
        otp_storage[email] = {
            "otp": otp,
            "timestamp": time.time()
        }
        
        success, msg = send_email_otp(email, otp)
        
        if success:
            return jsonify({"success": True, "message": f"OTP sent to {email}"}), 200
        else:
            return jsonify({"success": False, "message": "Failed to send OTP"}), 500
            
    except Exception as e:
        print(f"Error sending job OTP: {e}")
        return jsonify({"success": False, "message": str(e)}), 500

@job_bp.route("/update-job", methods=["POST"])
def update_job():
    try:
        data = request.json
        job_id = data.get("id") or data.get("_id")
        otp = data.get("otp")
        
        if not job_id or not otp:
            return jsonify({"success": False, "message": "Job ID and OTP are required"}), 400
            
        job = job_col.find_one({"_id": ObjectId(job_id)})
        if not job:
            return jsonify({"success": False, "message": "Job not found"}), 404
            
        email = job.get("email")
        stored_data = otp_storage.get(email)
        
        if not stored_data:
            return jsonify({"success": False, "message": "OTP not found. Please request a new one."}), 400

        if time.time() - stored_data.get("timestamp", 0) > 300: # 5 minutes expiration
            return jsonify({"success": False, "message": "OTP expired. Please request a new one."}), 400

        if stored_data.get("otp") != otp:
            return jsonify({"success": False, "message": "Invalid OTP"}), 400
            
        # Remove _id and otp from data before updating
        update_data = {k: v for k, v in data.items() if k not in ["_id", "id", "otp"]}
        
        job_col.update_one({"_id": ObjectId(job_id)}, {"$set": update_data})
        return jsonify({"success": True, "message": "Job updated successfully"}), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@job_bp.route("/delete-job", methods=["POST"])
def delete_job():
    try:
        data = request.json
        job_id = data.get("job_id")
        otp = data.get("otp")
        
        job = job_col.find_one({"_id": ObjectId(job_id)})
        if not job:
            return jsonify({"success": False, "message": "Job not found"}), 404
            
        email = job.get("email") or job.get("creatorEmail")
        stored_data = otp_storage.get(email)
        
        if not stored_data:
            return jsonify({"success": False, "message": "OTP not found. Please request a new one."}), 400
            
        if time.time() - stored_data.get("timestamp", 0) > 300: # 5 minutes expiration
            return jsonify({"success": False, "message": "OTP expired. Please request a new one."}), 400

        if stored_data.get("otp") != otp:
            return jsonify({"success": False, "message": "Invalid OTP"}), 400
            
        result = job_col.delete_one({"_id": ObjectId(job_id)})
        if result.deleted_count > 0:
            return jsonify({"success": True, "message": "Job deleted successfully"}), 200
        else:
            return jsonify({"success": False, "message": "Job could not be deleted"}), 500
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@job_bp.route("/get-jobs", methods=["GET"])
def get_jobs():
    try:
        if client is None or job_col is None:
            return jsonify({"success": False, "message": "Database not connected"}), 503
            
        # Auto-delete expired jobs (delete if lastDate < today)
        # Fix: Ensure we don't delete jobs with empty lastDate
        today_str = datetime.now().strftime('%Y-%m-%d')
        try:
            job_col.delete_many({
                "lastDate": {
                    "$lt": today_str, 
                    "$ne": "",
                    "$exists": True
                }
            })
        except Exception as e:
            print(f"Error auto-deleting jobs: {e}")
            
        # Fetch jobs from MongoDB, sorted by newest first
        jobs = list(job_col.find({}).sort("postedAt", -1))
        
        # Convert ObjectId to string and format date
        for job in jobs:
            job['_id'] = str(job['_id'])
            
            # Format posted date for frontend
            if 'postedAt' in job and job['postedAt']:
                try:
                    # Handle both datetime objects and strings
                    if isinstance(job['postedAt'], str):
                        dt = datetime.fromisoformat(job['postedAt'])
                    else:
                        dt = job['postedAt']
                    job['posted_date'] = dt.strftime('%Y-%m-%d')
                except:
                    job['posted_date'] = 'Recently'
            else:
                job['posted_date'] = 'Recently'
        
        return jsonify({"success": True, "jobs": jobs})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500