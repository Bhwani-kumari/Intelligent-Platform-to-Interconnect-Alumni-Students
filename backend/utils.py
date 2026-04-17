import json
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import pandas as pd
from dotenv import load_dotenv
import random
import string
import time
import uuid
import datetime

from database import alumni_col, requests_col, client

# Load environment variables from .env file
load_dotenv()

# pandas compatibility helper for older package versions

def pd_notna(value):
    if hasattr(pd, "notna"):
        return pd.notna(value)
    if hasattr(pd, "isnull"):
        return not pd.isnull(value)
    return value is not None and value == value

# Temporary storage for OTPs (in a real app, use a database or cache with expiry)
otp_storage = {} # Store as {email: otp_code}

def get_smtp_credentials():
    """
    Reads SMTP credentials from environment variables.
    """
    sender_email = os.getenv("SENDER_EMAIL")
    sender_password = os.getenv("SENDER_PASSWORD")

    # Fallback to default if .env is not configured or has placeholders
    if not sender_email or "your_email" in sender_email:
        sender_email = "kbhwani123@gmail.com"
    
    if not sender_password or "your_app_password" in sender_password:
        sender_password = "cvoigzqsjzwegufw"

    return sender_email, sender_password

def generate_otp():
    """Generates a 6-digit numeric OTP."""
    return ''.join(random.choices(string.digits, k=6))

def send_email_otp(email, otp):
    """Sends an OTP to the user's email using smtplib."""
    print(f"🚀 Sending OTP to: {email}")

    sender_email, sender_password = get_smtp_credentials()

    if not sender_email or not sender_password or "your.email" in sender_email:
        print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
        print("!!! WARNING: SENDER_EMAIL or SENDER_PASSWORD not configured.  !!!")
        print("!!! The application cannot send actual emails.                !!!")
        print("!!! Please edit the .env file with your                       !!!")
        print("!!! Gmail address and App Password.                           !!!")
        print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
        return False, "SMTP not configured"

    try:
        msg = MIMEMultipart()
        msg['From'] = sender_email
        msg['To'] = email
        msg['Subject'] = f"Your OTP Code: {otp}"
        
        body = f"""Hello,

Your One-Time Password (OTP) for account verification is: {otp}

This code is valid for 5 minutes. Do not share this code with anyone.

Regards,
Alumni Portal Team"""
        msg.attach(MIMEText(body, 'plain'))

        server = smtplib.SMTP('smtp.gmail.com', 587, timeout=30)
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, email, msg.as_string())
        server.quit()
        
        print(f"✅ OTP {otp} sent successfully to {email}")
        print(f"👉 NOTE: If email is not in Inbox, please check SPAM/JUNK folder of {email}")
        return True, "OTP sent successfully"
    except Exception as e:
        print(f"❌ Failed to send OTP to {email}: {e}")
        import traceback
        traceback.print_exc()
        return False, str(e)

def load_alumni():
    """Load college alumni/student data from Excel/CSV file into MongoDB"""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    excel_files = [
        os.path.join(base_dir, "alumni_dataset.xlsx"),
        os.path.join(base_dir, "alumni_dataset_100.xlsx"),
        os.path.join(base_dir, "alumni.xlsx"),
        os.path.join(base_dir, "college_alumni.xlsx"),
        os.path.join(base_dir, "students.xlsx"),
        os.path.join(base_dir, "college_students.xlsx"),
        os.path.join(base_dir, "archive", "alumni_dataset.xlsx"),
        os.path.join(base_dir, "dataset", "alumni_dataset_100.xlsx"),
        os.path.join(base_dir, "static", "backend", "archive", "alumni_dataset.xlsx"),
    ]
    
    csv_files = [
        os.path.join(base_dir, "alumni_dataset.csv"),
        os.path.join(base_dir, "students.csv"),
        os.path.join(base_dir, "college_alumni.csv"),
        os.path.join(base_dir, "archive", "students.csv"),
        os.path.join(base_dir, "archive", "alumni_dataset.csv"),
        os.path.join(base_dir, "static", "backend", "archive", "students.csv"),
    ]
    
    excel_file = None
    csv_file = None
    
    for file_path in excel_files:
        if os.path.exists(file_path):
            excel_file = file_path
            break
    
    if not excel_file:
        for file_path in csv_files:
            if os.path.exists(file_path):
                csv_file = file_path
                break
    
    if not excel_file and not csv_file:
        for file in os.listdir(base_dir):
            if file.endswith(".xlsx") and not file.startswith("~$"):
                excel_file = os.path.join(base_dir, file)
                break
            elif file.endswith(".csv"):
                csv_file = os.path.join(base_dir, file)
                break
    
    if not excel_file and not csv_file:
        parent_dir = os.path.dirname(base_dir)
        if os.path.exists(parent_dir):
            for file in os.listdir(parent_dir):
                if file.endswith(".xlsx") and not file.startswith("~$"):
                    excel_file = os.path.join(parent_dir, file)
                    break
                elif file.endswith(".csv"):
                    csv_file = os.path.join(parent_dir, file)
                    break
    
    if not excel_file and not csv_file:
        parent_dir = os.path.dirname(base_dir)
        search_dirs = [os.getcwd(), os.path.join(base_dir, "dataset"), os.path.join(parent_dir, "dataset")]
        for search_dir in search_dirs:
            if os.path.exists(search_dir):
                for file in os.listdir(search_dir):
                    if file.endswith(".xlsx") and not file.startswith("~$"):
                        excel_file = os.path.join(search_dir, file)
                        break
                    elif file.endswith(".csv"):
                        csv_file = os.path.join(search_dir, file)
                        break
            if excel_file or csv_file:
                break

    if excel_file:
        try:
            df = pd.read_excel(excel_file)
            data = df.to_dict(orient='records')
            normalized_data = []
            for record in data:
                normalized_record = {}
                for key, value in record.items():
                    key_lower = str(key).strip().lower()
                    if 'domain' in key_lower or 'field' in key_lower or 'stream' in key_lower or 'department' in key_lower or 'dept' in key_lower:
                        normalized_record['Domain'] = str(value) if pd_notna(value) else ""
                    elif 'skill' in key_lower or 'technology' in key_lower or 'expertise' in key_lower:
                        if pd_notna(value):
                            if isinstance(value, str):
                                normalized_record['Skills'] = [s.strip() for s in str(value).replace(';', ',').replace('|', ',').split(',') if s.strip()]
                            else:
                                normalized_record['Skills'] = [str(value)]
                        else:
                            normalized_record['Skills'] = []
                    elif 'email' in key_lower or 'gmail' in key_lower or 'mail' in key_lower or 'e-mail' in key_lower:
                        normalized_record['Email'] = str(value).strip().lower() if pd_notna(value) else ""
                    elif 'name' in key_lower or 'student name' in key_lower or 'alumni name' in key_lower:
                        normalized_record['Name'] = str(value) if pd_notna(value) else ""
                    elif 'company' in key_lower or 'organization' in key_lower or 'workplace' in key_lower:
                        normalized_record['Company'] = str(value) if pd_notna(value) else ""
                    elif 'registration' in key_lower or 'reg' in key_lower or 'roll' in key_lower:
                        normalized_record['Registration'] = str(value) if pd_notna(value) else ""
                    elif 'batch' in key_lower or 'year' in key_lower or 'passout' in key_lower:
                        normalized_record['Batch'] = str(value) if pd_notna(value) else ""
                    else:
                        normalized_record[key] = value if pd_notna(value) else ""
                
                email = normalized_record.get('Email', '')
                if email and '@' in email and email.strip():
                    normalized_data.append(normalized_record)
            
            if normalized_data:
                if alumni_col is not None:
                    try:
                        alumni_col.delete_many({})
                        alumni_col.insert_many(normalized_data)
                    except Exception as e:
                        print(f"⚠️ Database operation failed (running in offline mode): {e}")
                else:
                    print("❌ Database not connected. Cannot load alumni data into MongoDB.")
                return normalized_data
            else:
                print(f"⚠️ No valid records found with email addresses in Excel file")
        except Exception as e:
            print(f"❌ Error loading Excel file {excel_file}: {e}")
            import traceback
            traceback.print_exc()
    
    if csv_file and not excel_file:
        try:
            df = pd.read_csv(csv_file)
            data = df.to_dict(orient='records')
            normalized_data = []
            
            for record in data:
                normalized_record = {}
                for key, value in record.items():
                    key_lower = str(key).strip().lower()
                    if 'domain' in key_lower or 'field' in key_lower or 'stream' in key_lower or 'department' in key_lower or 'dept' in key_lower:
                        normalized_record['Domain'] = str(value) if pd_notna(value) else ""
                    elif 'skill' in key_lower or 'technology' in key_lower or 'expertise' in key_lower:
                        if pd_notna(value):
                            if isinstance(value, str):
                                normalized_record['Skills'] = [s.strip() for s in str(value).replace(';', ',').replace('|', ',').split(',') if s.strip()]
                            else:
                                normalized_record['Skills'] = [str(value)]
                        else:
                            normalized_record['Skills'] = []
                    elif 'email' in key_lower or 'gmail' in key_lower or 'e-mail' in key_lower:
                        normalized_record['Email'] = str(value).strip() if pd_notna(value) else ""
                    elif 'name' in key_lower or 'student name' in key_lower:
                        normalized_record['Name'] = str(value) if pd_notna(value) else ""
                    elif 'company' in key_lower or 'organization' in key_lower:
                        normalized_record['Company'] = str(value) if pd_notna(value) else ""
                    else:
                        normalized_record[key] = value if pd_notna(value) else ""
                
                email = normalized_record.get('Email', '')
                if email and '@' in email and email.strip():
                    normalized_data.append(normalized_record)
            
            if normalized_data:
                if alumni_col is not None:
                    print(f"🔄 Deleting existing data and inserting {len(normalized_data)} records into 'alumni' collection...")
                    alumni_col.delete_many({})
                    alumni_col.insert_many(normalized_data)
                    print("✅ Data insertion complete.")
                else:
                    print("❌ Database not connected. Cannot load alumni data into MongoDB.")
                return normalized_data
        except Exception as e:
            print(f"❌ Error loading CSV file {csv_file}: {e}")
            import traceback
            traceback.print_exc()
    
    if not excel_file and not csv_file:
        # Check for alumni.json as fallback
        json_file = os.path.join(base_dir, "alumni.json")
        if os.path.exists(json_file):
            try:
                print(f"📄 Found alumni.json. Loading data from JSON...")
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                if data:
                    if alumni_col is not None:
                        try:
                            alumni_col.delete_many({})
                            alumni_col.insert_many(data)
                        except Exception as e:
                            print(f"⚠️ Database operation failed (running in offline mode): {e}")
                    return data
            except Exception as e:
                print(f"❌ Error loading alumni.json: {e}")

        print(f"⚠️ No Excel or CSV file found for college alumni dataset.")
        print(f"📋 Please add your college alumni Excel file (.xlsx or .csv) in the project folder.")
        print(f"🔍 Scanned locations: {base_dir}, {os.path.dirname(base_dir)}, {os.getcwd()}")
        print(f"📋 Expected file names: alumni_dataset.xlsx, students.xlsx, college_alumni.xlsx, etc.")
    
    return []

alumni_data_cache = load_alumni()
if alumni_data_cache:
    print(f"✅ Alumni data cache loaded with {len(alumni_data_cache)} records.")
else:
    print(f"⚠️ No alumni data loaded into cache.")


def save_request(request_data):
    """Saves a connection request to MongoDB."""
    if client is None or requests_col is None:
        print("❌ Database not connected. Cannot save request.")
        return False

    try:
        requests_col.insert_one(request_data)
        print(f"✅ Request {request_data.get('request_id')} saved to MongoDB.")
        return True
    except Exception as e:
        print(f"❌ Error saving request to MongoDB: {e}")
        return False

def get_requests_by_student(student_email):
    """Gets all connection requests made by a student from MongoDB."""
    if client is None or requests_col is None:
        print("❌ Database not connected. Cannot get requests.")
        return []
    
    try:
        requests_list = list(requests_col.find({"student_email": student_email}, {"_id": 0}))
        return requests_list
    except Exception as e:
        print(f"❌ Error fetching requests from MongoDB: {e}")
        return []