import pandas as pd

# Load dataset
df = pd.read_csv("archive/students.csv")

print(df.head())
print(df.info())
# ---------------- DATA CLEANING ----------------

# Remove empty rows
df = df.dropna()

# Convert Department to lowercase
df['Department'] = df['Department'].str.lower().str.strip()

# Convert GPA to number
df['GPA'] = pd.to_numeric(df['GPA'], errors='coerce')

print("After Cleaning:")
print(df.head())
print(df.shape)
from sklearn.preprocessing import LabelEncoder
from sklearn.cluster import KMeans

# Encode Department
le = LabelEncoder()
df['DeptEncoded'] = le.fit_transform(df['Department'])

# Select features for training
X = df[['DeptEncoded', 'GPA', 'GraduationYear']]

# Train model
kmeans = KMeans(n_clusters=5, random_state=42)
df['Cluster'] = kmeans.fit_predict(X)

print("Training completed ✅")
print(df[['Name', 'Department', 'GPA', 'Cluster']].head())
def recommend_students(department, min_gpa):
    department = department.lower()

    try:
        dept_code = le.transform([department])[0]
    except:
        return "Department not found"

    results = df[
        (df['DeptEncoded'] == dept_code) &
        (df['GPA'] >= min_gpa)
    ]

    return results[['Name', 'Email', 'Department', 'GPA', 'GraduationYear']]
# -------- TEST RECOMMENDATION --------
output = recommend_students("computer science", 3.5)
print(output)
