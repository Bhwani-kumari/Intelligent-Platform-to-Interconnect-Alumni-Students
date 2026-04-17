import json
import os
from flask import Blueprint, request, jsonify

from utils import load_alumni
from database import student_col, alumni_col, client, db_connection_error

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
except ImportError:
    TfidfVectorizer = None
    cosine_similarity = None
    print("⚠️  WARNING: scikit-learn is not installed. AI Matching features will be disabled.")

matching_bp = Blueprint('matching', __name__)


def normalize_text(value):
    if not value:
        return ""
    text = str(value).lower()
    text = text.replace('/', ' ').replace('-', ' ').replace('+', ' ').replace(',', ' ')
    text = text.replace('machine learning', 'ml')
    text = text.replace('deep learning', 'dl')
    text = text.replace('artificial intelligence', 'ai')
    text = text.replace('cloud computing', 'cloud')
    text = text.replace('embedded c', 'embedded c')
    text = ' '.join(text.split())
    return text.strip()


def calculate_matches(student_data):
    """
    Agentic AI Logic: Matches a student profile against the alumni knowledge base
    using a weighted scoring system (Domain, Skills, Seniority).
    """
    # 1. Extract Student Context
    student_domain = str(student_data.get("domain") or student_data.get("Domain") or "").lower().strip()
    
    raw_skills = student_data.get("skills") or student_data.get("Skills") or []
    if isinstance(raw_skills, str):
        student_skills = [s.strip().lower() for s in raw_skills.split(',') if s.strip()]
    else:
        student_skills = [str(s).strip().lower() for s in raw_skills]
        
    try:
        student_end_year = int(student_data.get("endYear") or 0)
    except:
        student_end_year = 0

    # 2. Retrieve Knowledge Base (Alumni Data)
    all_alumni = []
    
    # Priority: MongoDB -> Local Files
    if client and alumni_col is not None:
        try:
            all_alumni = list(alumni_col.find({}, {"_id": 0}))
        except Exception as e:
            print(f"⚠️ MongoDB Read Error: {e}")
    
    local_alumni = load_alumni()
    if not all_alumni:
        print("📂 Agent: MongoDB empty/unavailable. Loading from local datasets (.xlsx/.csv)...")
        all_alumni = local_alumni
    else:
        # merge local alumni records so domains outside DB also appear
        print(f"📂 Agent: Merging local alumni records ({len(local_alumni)} available) into DB results ({len(all_alumni)}).")
        existing_keys = set()
        for alum in all_alumni:
            key = (str(alum.get('Email') or alum.get('email') or alum.get('Name') or alum.get('name') or '')).strip().lower()
            if key:
                existing_keys.add(key)
        for alum in local_alumni:
            key = (str(alum.get('Email') or alum.get('email') or alum.get('Name') or alum.get('name') or '')).strip().lower()
            if key and key not in existing_keys:
                all_alumni.append(alum)
    
    if not all_alumni:
        return []

    # 3. Agent Reasoning & Scoring Engine
    scored_alumni = []
    
    # Setup TF-IDF for semantic skill matching
    use_tfidf = False
    cosine_sims = []
    
    if TfidfVectorizer and student_skills and len(all_alumni) > 0:
        try:
            alumni_docs = []
            for alum in all_alumni:
                # Smart Indexing: Domain aur About ko bhi include karein taaki accuracy alag aaye
                d = str(alum.get("Domain") or alum.get("domain") or "")
                s_raw = alum.get("Skills") or alum.get("skills") or []
                s_str = " ".join(s_raw) if isinstance(s_raw, list) else str(s_raw)
                a = str(alum.get("About") or alum.get("about") or "")
                
                # Combined profile text for better AI matching
                alumni_docs.append(f"{d} {s_str} {a}".lower().strip())
            
            # Student profile document
            student_doc = f"{student_domain} {' '.join(student_skills)}".lower().strip()
            
            vectorizer = TfidfVectorizer()
            tfidf_matrix = vectorizer.fit_transform(alumni_docs + [student_doc])
            
            student_vec = tfidf_matrix[-1]
            alumni_vecs = tfidf_matrix[:-1]
            
            cosine_sims = cosine_similarity(student_vec, alumni_vecs).flatten()
            use_tfidf = True
        except Exception as e:
            print(f"⚠️ Agent: TF-IDF calculation failed: {e}")

    for idx, alum in enumerate(all_alumni):
        reasons = []
        
        # 1. Domain Contribution (Max 25%)
        domain_contribution = 0
        alum_domain = str(alum.get("Domain") or alum.get("domain") or "")
        normalized_alum_domain = normalize_text(alum_domain)
        normalized_student_domain = normalize_text(student_domain)
        if normalized_student_domain and normalized_alum_domain:
            if normalized_student_domain == normalized_alum_domain:
                domain_contribution = 25
                reasons.append(f"🎯 Exact Domain Match: {alum_domain.title()}")
            elif normalized_student_domain in normalized_alum_domain or normalized_alum_domain in normalized_student_domain:
                domain_contribution = 15
                reasons.append(f"📂 Related Domain: {alum_domain.title()}")
        
        # 2. Semantic/AI Contribution (Max 10%)
        semantic_contribution = 0
        if use_tfidf:
            sim_score = cosine_sims[idx]
            semantic_contribution = sim_score * 10
            if sim_score > 0.2: # This 'score' variable here is actually the TF-IDF contribution
                reasons.append(f"🔥 High Skill Match ({int(sim_score*100)}%)")
            elif sim_score > 0.1:
                reasons.append(f"✅ Good Skill Alignment ({int(sim_score*100)}%)")
        
        # 3. Direct Skill Proportionate Match (Max 65%)
        alum_skills_raw = alum.get("Skills") or alum.get("skills") or []
        if isinstance(alum_skills_raw, str):
            alum_skills_list = [normalize_text(s) for s in alum_skills_raw.split(',') if s.strip()]
        else:
            alum_skills_list = [normalize_text(s) for s in alum_skills_raw if str(s).strip()]
        
        normalized_student_skills = [normalize_text(s) for s in student_skills if str(s).strip()]
        common_skills = set()
        for student_skill in normalized_student_skills:
            for alum_skill in alum_skills_list:
                if student_skill and alum_skill and (student_skill in alum_skill or alum_skill in student_skill):
                    common_skills.add(alum_skill)
                    break
        
        skill_contribution = 0
        if alum_skills_list:
            match_ratio = len(common_skills) / len(alum_skills_list)
            skill_contribution = match_ratio * 65
            
        if common_skills:
            top_3 = list(common_skills)[:3]
            formatted_skills = ", ".join([s.title() for s in top_3])
            reasons.append(f"🛠️ Matches {len(common_skills)}/{len(alum_skills_list)} alumni skills: {formatted_skills}")
        elif student_domain == alum_domain:
            reasons.append("ℹ️ Profile has no skills listed, matching based on Domain expertise.")

        # 4. Seniority Bonus (Max 5%)
        seniority_bonus = 0
        try:
            alum_year = int(alum.get("endYear") or alum.get("EndYear") or 0)
            if student_end_year > 0 and alum_year > 0:
                diff = student_end_year - alum_year
                if diff >= 3:
                    seniority_bonus = 5
                    reasons.append(f"🎓 Senior Mentor ({diff} years senior)")
                elif diff > 0:
                    seniority_bonus = 2
                    reasons.append("🤝 Peer Mentor (Recent Grad)")
        except:
            pass
            
        # Final Calculation
        final_score = round(domain_contribution + skill_contribution + semantic_contribution + seniority_bonus, 2)
        final_score = min(100, final_score)

        # Apply threshold for relevance to the final combined score
        if final_score > 10:
            alum["match_score"] = final_score
            alum["match_reasons"] = reasons
            scored_alumni.append(alum)

    # 4. Ranking
    scored_alumni.sort(key=lambda x: x["match_score"], reverse=True)
    return scored_alumni[:50] # Return top 50 matches

@matching_bp.route("/submit-student", methods=["POST"])
def submit_student():
    print("🤖 Agentic AI: Processing student submission for matching...")
    data = request.json
    
    # Basic validation
    if not data:
        return jsonify({"error": "No data provided"}), 400

    # Save student data if MongoDB is available
    if client and student_col is not None:
        try:
            email = data.get("email") or data.get("Email")
            if email:
                student_col.update_one({"Email": email}, {"$set": data}, upsert=True)
            else:
                student_col.insert_one(data)
        except Exception as e:
            print(f"⚠️ Database Save Warning: {e}")

    # Run Agentic Matching
    matches = calculate_matches(data)
    return jsonify(matches)

@matching_bp.route("/get-alumni-for-student", methods=["POST"])
def get_alumni_for_student():
    """
    Allows the dashboard to request matches for a logged-in user 
    using their stored profile data without re-submitting the form.
    """
    print("🤖 Agentic AI: Fetching matches for existing student...")
    data = request.json
    email = data.get("email")
    
    if not email:
        return jsonify({"error": "Email is required"}), 400
        
    student_profile = None
    if client and student_col is not None:
        student_profile = student_col.find_one({"Email": email}, {"_id": 0})
    
    if not student_profile:
        return jsonify({"error": "Student profile not found. Please update your profile."}), 404
        
    matches = calculate_matches(student_profile)
    return jsonify(matches)