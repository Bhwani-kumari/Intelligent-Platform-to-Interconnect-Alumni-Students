from database import student_col, alumni_col, requests_col

def view_data():
    print("\n" + "="*50)
    print("👀 VIEWING DATABASE CONTENT")
    print("="*50)

    if student_col is None:
        print("❌ Database not connected. Check your internet or .env file.")
        return

    # 1. STUDENTS
    students = list(student_col.find({}, {"_id": 0}))
    print(f"\n👤 STUDENTS (Total: {len(students)})")
    print("-" * 40)
    if not students:
        print("   (No students found)")
    for i, s in enumerate(students, 1):
        print(f"{i}. Name: {s.get('fullName') or s.get('Name')}")
        print(f"   Email: {s.get('Email')}")
        print(f"   Password: {s.get('password')}")
        print("-" * 20)

    # 2. REQUESTS
    requests_count = requests_col.count_documents({})
    print(f"\n📩 REQUESTS (Total: {requests_count})")
    print("-" * 40)
    for r in requests_col.find({}, {"_id": 0}):
        print(f"   {r.get('student_email')} -> {r.get('alumni_email')} ({r.get('status')})")

    print("\n" + "="*50)

if __name__ == "__main__":
    view_data()