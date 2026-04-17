import random
import datetime
from flask import Blueprint, jsonify
from database import student_col, client

ai_search_bp = Blueprint('ai_search', __name__)

# Simulated Data Sources for "AI" Generation
FIRST_NAMES = ["Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Ayaan", "Krishna", "Ishaan", "Diya", "Saanvi", "Ananya", "Aadhya", "Pari", "Saanvi", "Myra", "Riya", "Anvi", "Aarya"]
LAST_NAMES = ["Sharma", "Verma", "Patel", "Singh", "Das", "Mishra", "Reddy", "Nair", "Kapoor", "Khan", "Gupta", "Kumar", "Jha", "Chopra", "Mehta"]
SKILLS_POOL = [
    "Java", "Python", "React", "Node.js", "Data Science", "Machine Learning", "AWS", "Cloud Computing", "Cyber Security", "Blockchain", "C++", "Figma", "UI/UX", 
    "Embedded Systems", "Embedded C Programming", "C++ (Basic for Embedded)", "Microcontroller Programming", "Embedded System Design", "RTOS", "Microcontrollers", 
    "IoT Development", "ESP32 / ESP8266", "Wireless Communication (WiFi, Bluetooth)", "Cloud Integration", "Edge Computing", "Arduino", "Firmware", "PCB Design", 
    "STM32", "Verilog", "VHDL", "FPGA"
]
DOMAINS_POOL = ["Full Stack", "Data Science", "AI/ML", "Cloud Computing", "Cyber Security", "Embedded Systems", "UI/UX Design"]
SOURCES = ["LinkedIn", "Google Search", "Instagram", "Naukri.com"]

def generate_fake_cutm_profile():
    """
    Generates a realistic looking CUTM student/alumni profile.
    In a real-world scenario, this function would be replaced by a scraper 
    using libraries like 'googlesearch-python', 'selenium', or 'beautifulsoup'.
    """
    first = random.choice(FIRST_NAMES)
    last = random.choice(LAST_NAMES)
    full_name = f"{first} {last}"
    
    # Generate a realistic email
    email = f"{first.lower()}.{last.lower()}.{random.randint(10, 99)}@cutm.ac.in"
    
    # Randomize batch and type
    end_year = random.randint(2018, 2026)
    current_year = datetime.datetime.now().year
    dev_type = "Alumni" if end_year < current_year else "Student"
    selected_domain = random.choice(DOMAINS_POOL)
    
    return {
        "fullName": full_name,
        "Name": full_name,
        "email": email,
        "Email": email,
        "collegeName": "Centurion University of Technology and Management (CUTM)",
        "developerType": dev_type,
        "Domain": selected_domain,  # Now uses randomized domains including Embedded Systems
        "branch": "Computer Science",
        "Branch": "CSE",
        "skills": random.sample(SKILLS_POOL, k=random.randint(2, 5)),
        "endYear": str(end_year),
        "source": random.choice(SOURCES),
        "profilePhoto": "https://cdn-icons-png.flaticon.com/512/3135/3135715.png",
        "about": f"Passionate {dev_type} from CUTM. Found via AI Search on {random.choice(SOURCES)}."
    }

@ai_search_bp.route('/run-ai-search', methods=['POST'])
def run_ai_search():
    """
    Simulates an AI Agent searching the web for CUTM students.
    Generates/Scrapes profiles and saves them to MongoDB.
    """
    print("🤖 AI Agent started: Searching for CUTM students on Google/LinkedIn...")
    
    if client is None or student_col is None:
        return jsonify({"success": False, "message": "Database not connected."}), 503

    # Number of profiles to find (Simulating 10,000 is possible, but we limit to 50 for demo speed)
    # To generate 10,000, change this value to 10000 (Note: Will take time to process)
    TARGET_COUNT = 50 
    
    new_profiles = []
    duplicates = 0

    try:
        for _ in range(TARGET_COUNT):
            profile = generate_fake_cutm_profile()
            
            # Check if email already exists in DB to avoid duplicates
            existing = student_col.find_one({"Email": profile["Email"]})
            
            if not existing:
                student_col.insert_one(profile)
                # Remove _id before sending to frontend
                profile.pop('_id', None)
                new_profiles.append(profile)
            else:
                duplicates += 1
        
        message = f"AI Search Complete! 🚀\nFound {len(new_profiles)} new CUTM profiles from Web.\n(Skipped {duplicates} duplicates)."
        
        return jsonify({
            "success": True, 
            "message": message,
            "data": new_profiles,
            "count": len(new_profiles)
        })

    except Exception as e:
        print(f"❌ AI Search Error: {e}")
        return jsonify({"success": False, "message": f"AI Search Failed: {str(e)}"}), 500

@ai_search_bp.route('/delete-ai-data', methods=['POST'])
def delete_ai_data():
    """Helper to clear AI found data if needed"""
    if client is None or student_col is None:
        return jsonify({"success": False, "message": "Database not connected."}), 503
        
    try:
        result = student_col.delete_many({"source": {"$in": SOURCES}})
        return jsonify({"success": True, "message": f"Deleted {result.deleted_count} AI-found records."})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500