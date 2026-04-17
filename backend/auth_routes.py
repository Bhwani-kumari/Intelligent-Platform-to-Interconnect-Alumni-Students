import json
import os
import time
import datetime
from flask import Blueprint, request, jsonify

from utils import otp_storage, generate_otp, send_email_otp, alumni_data_cache
from database import student_col, alumni_col, client, db_connection_error

auth_bp = Blueprint('auth', __name__)

@auth_bp.route("/send-otp", methods=["POST"])
def send_otp():
    data = request.json
    email = data.get("email", "").strip().lower()

    if not email:
        return jsonify({"success": False, "message": "Email is required."} ), 400

    current_time = time.time()
    
    # Check if a valid OTP already exists (generated less than 60 seconds ago)
    if email in otp_storage:
        stored_data = otp_storage[email]
        # Handle dictionary format
        if isinstance(stored_data, dict):
            if current_time - stored_data.get('timestamp', 0) < 300: # Increased to 5 mins
                otp = stored_data['otp']
                print(f"♻️ Reusing valid OTP for {email}: {otp}")
                success, message = send_email_otp(email, otp)
                msg = "OTP sent successfully!" if success else "OTP generated! (Check server console)"
                return jsonify({"success": True, "message": msg}), 200

    otp = generate_otp()
    # Store OTP with timestamp to prevent race conditions
    otp_storage[email] = {
        "otp": otp,
        "timestamp": current_time
    }
    
    # Print OTP to console
    print(f"\n{'='*40}\n🔑 GENERATED OTP for {email}: {otp}\n{'='*40}\n")

    # Simulate sending email
    success, message = send_email_otp(email, otp)
    
    # Always return success so user can enter OTP from console if email fails
    # This ensures account creation is possible even if SMTP fails
    msg = "OTP sent successfully!" if success else "OTP generated! (Check server console if email not received)"
    return jsonify({"success": True, "message": msg}), 200

@auth_bp.route("/verify-otp", methods=["POST"])
def verify_otp():
    data = request.json
    email = data.get("email", "").strip().lower()
    user_otp = data.get("otp", "").strip()

    if not email or not user_otp:
        return jsonify({"success": False, "message": "Email and OTP are required."} ), 400

    stored_data = otp_storage.get(email)
    stored_otp = None
    
    if isinstance(stored_data, dict):
        stored_otp = stored_data.get("otp")
    elif isinstance(stored_data, str): # Fallback for old format
        stored_otp = stored_data

    print(f"🔍 DEBUG: Verifying OTP for {email}")
    print(f"   - User Entered: {user_otp}")
    print(f"   - Stored in Server: {stored_otp}")

    if stored_otp and stored_otp == user_otp:
        # del otp_storage[email]  # OTP consumed
        return jsonify({"success": True, "message": "OTP verified successfully!"}), 200
    else:
        return jsonify({"success": False, "message": "Invalid OTP."} ), 400

@auth_bp.route("/create-account", methods=["POST"])
def create_account():
    try:
        if client is None or student_col is None:
            msg = f"Database error: {db_connection_error}" if db_connection_error else "Database not connected."
            return jsonify({"success": False, "message": msg}), 503

        data = request.json
        if not data:
            return jsonify({"success": False, "message": "Invalid request data"}), 400
        
        # Handle email case-insensitively from input
        email_input = data.get("email") or data.get("Email") or ""
        mode = data.get("mode", "create")
        email_cleaned = email_input.strip().lower()

        account_data = {
            "fullName": data.get("fullName", ""),
            "Name": data.get("fullName", ""),
            "registrationNumber": data.get("registrationNumber", ""),
            "collegeName": data.get("collegeName", ""),
            "course": data.get("course", ""),
            "Course": data.get("course", ""),
            "email": email_cleaned,
            "Email": email_cleaned,
            "education": data.get("education", ""),
            "Education": data.get("education", ""),
            "developerType": data.get("developerType", ""),
            "Domain": data.get("developerType", ""),
            "branch": data.get("branch", ""),
            "Branch": data.get("branch", ""),
            "skills": data.get("skills", []),
            "Skills": data.get("skills", []),
            "company": data.get("company", ""),
            "Company": data.get("company", ""),
            "batch": data.get("batch", ""),
            "Batch": data.get("batch", ""),
            "dob": data.get("dob", ""),
            "currentYear": data.get("currentYear", ""),
            "yearsExperience": data.get("yearsExperience", ""),
            "experienceStartDate": data.get("experienceStartDate", ""),
            "startYear": data.get("startYear", ""),
            "endYear": data.get("endYear", ""),
            "about": data.get("about", ""),
            "About": data.get("about", ""),
            "profilePhoto": data.get("profilePhoto", ""),
            "resume": data.get("resume", "")
        }

        # Only update password if it is provided in the request
        if "password" in data and data["password"]:
            account_data["password"] = str(data.get("password", "")).strip()
        
        # Auto-determine Alumni vs Student based on End Year
        if account_data["endYear"]:
            try:
                current_year = datetime.datetime.now().year
                end_year_int = int(account_data["endYear"])
                if end_year_int < current_year:
                    account_data["developerType"] = "Alumni"
                    account_data["Domain"] = "Alumni"
                else:
                    account_data["developerType"] = "Student"
                    account_data["Domain"] = "Student"
            except ValueError:
                pass

        email = email_cleaned
        if not email:
            return jsonify({"success": False, "message": "Email is required"}), 400

        try:
            existing = student_col.find_one({"Email": email})
            
            if mode == "create":
                # If account exists AND already has a password, block creation
                if existing and existing.get("password"):
                    return jsonify({"success": False, "message": "Your account is already created."}), 400
                
                if existing:
                    # Account exists (maybe from Log File) but has no password, so we update it
                    student_col.update_one({"Email": email}, {"$set": account_data})
                else:
                    student_col.insert_one(account_data)
                print(f"✅ Account CREATED successfully for: {email}")
                
                # Also insert into alumni collection
                if alumni_col is not None:
                    alumni_data_copy = account_data.copy()
                    if "_id" in alumni_data_copy:
                        del alumni_data_copy["_id"]
                    alumni_col.update_one({"Email": email}, {"$set": alumni_data_copy}, upsert=True)

                return jsonify({"success": True, "message": "Account created successfully"})
            else:
                # Update Mode
                if existing:
                    student_col.update_one({"Email": email}, {"$set": account_data})
                    print(f"✅ Account UPDATED successfully for: {email}")
                    if alumni_col is not None:
                        alumni_col.update_one({"Email": email}, {"$set": account_data}, upsert=True)
                    return jsonify({"success": True, "message": "Account updated successfully"})
                else:
                    return jsonify({"success": False, "message": "Account not found. Please register first."}), 404

        except Exception as e:
            print(f"❌ Error saving to MongoDB: {e}")
            return jsonify({"success": False, "message": "Failed to save account to database."}), 500
        
    except Exception as e:
        print(f"❌ Create account error: {e}")
        return jsonify({"success": False, "message": f"Server error: {str(e)}"}), 500

@auth_bp.route("/login", methods=["POST"])
def login():
    try:
        if client is None or student_col is None:
            msg = f"Database error: {db_connection_error}" if db_connection_error else "Database not connected."
            return jsonify({"success": False, "message": msg}), 503

        data = request.json
        print(f"🔑 Received LOGIN request. Keys: {list(data.keys())}")
        if not data:
            return jsonify({"success": False, "message": "Invalid request data"}), 400

        email = data.get("email", "").strip().lower()
        password = str(data.get("password", "")).strip()

        if not email or not password:
            return jsonify({"success": False, "message": "Email and password are required."}), 400

        # Find user case-insensitively
        user = student_col.find_one({"Email": email}) or student_col.find_one({"email": email})

        if not user:
            return jsonify({"success": False, "message": "User not found. Please register first."}), 404

        stored_password = str(user.get("password", "")).strip()
        print(f"🔐 Login Debug: Email={email} | Entered='{password}' | Stored='{stored_password}'")

        if not stored_password:
            return jsonify({"success": False, "message": "Account exists but password is not set. Please Register again."}), 401

        if stored_password != password:
            return jsonify({"success": False, "message": "Invalid password"}), 401

        return jsonify({"success": True, "message": "Login successful"})

    except Exception as e:
        print(f"❌ Login error: {e}")
        return jsonify({"success": False, "message": f"Server error: {str(e)}"}), 500

@auth_bp.route("/reset-password", methods=["POST"])
def reset_password():
    try:
        data = request.json
        print(f"📝 Reset Password Request Data: {data}") # Debugging

        # Handle various key casings and ensure fields are present
        email = (data.get("email") or data.get("Email") or "").strip().lower()
        
        # Robust OTP extraction (handle int/str)
        raw_otp = data.get("otp") or data.get("OTP")
        otp = str(raw_otp).strip() if raw_otp is not None else ""
        
        new_password = (data.get("newPassword") or data.get("new_password") or data.get("password") or "").strip()

        if not email or not otp or not new_password:
            print(f"❌ Reset Password Failed: Missing Fields.\n   Email: '{email}'\n   OTP: '{otp}'\n   Password: '{new_password}'")
            return jsonify({"success": False, "message": "All fields are required (Email, OTP, New Password)."}), 400

        stored_data = otp_storage.get(email)
        stored_otp = None
        
        if isinstance(stored_data, dict):
            stored_otp = stored_data.get("otp")
        else:
            stored_otp = stored_data

        if stored_otp and stored_otp == otp:
            del otp_storage[email] # Consume OTP
            result = student_col.update_one({"Email": email}, {"$set": {"password": new_password}})
            
            if result.matched_count > 0:
                return jsonify({"success": True, "message": "Password reset successfully!"})
            else:
                return jsonify({"success": False, "message": "Account not found."}), 404
        else:
            return jsonify({"success": False, "message": "Invalid OTP."}), 400

    except Exception as e:
        print(f"❌ Reset password error: {e}")
        return jsonify({"success": False, "message": str(e)}), 500

@auth_bp.route("/change-password", methods=["POST"])
def change_password():
    try:
        if client is None or student_col is None:
            return jsonify({"success": False, "message": "Database not connected"}), 503

        data = request.json
        email = data.get("email", "").strip().lower()
        old_password = data.get("oldPassword", "")
        new_password = data.get("newPassword", "")

        if not email or not new_password:
            return jsonify({"success": False, "message": "Email and new password are required."}), 400

        user = student_col.find_one({"Email": email})
        if not user:
            return jsonify({"success": False, "message": "User not found."}), 404

        # Update password directly
        student_col.update_one({"Email": email}, {"$set": {"password": new_password}})
        return jsonify({"success": True, "message": "Password updated successfully!"})

    except Exception as e:
        print(f"❌ Change password error: {e}")
        return jsonify({"success": False, "message": f"Server error: {str(e)}"}), 500

@auth_bp.route("/delete-account", methods=["POST"])
def delete_account():
    try:
        if client is None or student_col is None:
            return jsonify({"success": False, "message": "Database not connected"}), 503

        data = request.json
        email = data.get("email", "").strip().lower()

        if not email:
            return jsonify({"success": False, "message": "Email is required"}), 400

        # Delete from students collection
        result = student_col.delete_one({"$or": [{"Email": email}, {"email": email}]})
        
        # Also delete from alumni collection if it exists there
        if alumni_col is not None:
            alumni_col.delete_one({"$or": [{"Email": email}, {"email": email}]})

        if result.deleted_count > 0:
            print(f"🗑️ Account deleted for: {email}")
            return jsonify({"success": True, "message": "Account deleted successfully"})
        else:
            return jsonify({"success": False, "message": "Account not found"}), 404
            
    except Exception as e:
        print(f"❌ Delete account error: {e}")
        return jsonify({"success": False, "message": f"Server error: {str(e)}"}), 500
