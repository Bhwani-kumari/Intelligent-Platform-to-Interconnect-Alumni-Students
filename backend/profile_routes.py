import json
import os
from flask import Blueprint, request, jsonify

from utils import alumni_data_cache
from database import student_col, client

profiles_bp = Blueprint('profiles', __name__)

@profiles_bp.route("/update-account", methods=["POST"])
def update_account():
    try:
        data = request.json
        if not data:
            return jsonify({"success": False, "message": "Invalid request data"}), 400
        
        email = data.get("email", "").strip().lower()
        if not email:
            return jsonify({"success": False, "message": "Email is required"}), 400

        if 'skills' in data:
            data['Skills'] = data['skills']
        if 'Skills' in data:
            data['skills'] = data['Skills']

        if client is None or student_col is None:
            return jsonify({"success": False, "message": "Database not connected"}), 503

        try:
            result = student_col.update_one({"Email": email}, {"$set": data})
            if result.matched_count == 0:
                full_profile = {}
                for alumni in alumni_data_cache:
                    if (alumni.get("Email") or alumni.get("email")) == email:
                        full_profile = alumni.copy()
                        break
                
                full_profile.update(data)
                if "Email" not in full_profile: full_profile["Email"] = email
                
                student_col.insert_one(full_profile)
            return jsonify({"success": True, "message": "Account updated successfully"})
        except Exception as e:
            print(f"Error updating in MongoDB: {e}")
            return jsonify({"success": False, "message": "Database error"}), 500

    except Exception as e:
        print(f"❌ Update account error: {e}")
        return jsonify({"success": False, "message": f"Server error: {str(e)}"}), 500

@profiles_bp.route("/get-all-profiles", methods=["GET"])
def get_all_profiles():
    try:
        if client is None or student_col is None:
            return jsonify({"success": False, "message": "Database not connected", "profiles": []}), 503
        
        try:
            profiles = list(student_col.find({}, {"_id": 0}))
        except Exception as e:
            print(f"Error reading from MongoDB: {e}")
            return jsonify({"success": False, "message": "Database error", "profiles": []}), 500

        return jsonify({"success": True, "profiles": profiles, "count": len(profiles)})
        
    except Exception as e:
        print(f"❌ Get profiles error: {e}")
        return jsonify({"success": False, "message": f"Server error: {str(e)}", "profiles": []}), 500

@profiles_bp.route("/get-profile/<string:email>")
def get_profile(email):
    profile = None
    if client is not None and student_col is not None:
        profile = student_col.find_one({"Email": email}, {"_id": 0})

    if not profile:
        for alumni in alumni_data_cache:
            if (alumni.get("Email") or alumni.get("email")) == email:
                profile = alumni
                break

    if profile:
        return jsonify({"success": True, "profile": profile})
    else:
        return jsonify({"success": False, "message": "Profile not found"}), 404