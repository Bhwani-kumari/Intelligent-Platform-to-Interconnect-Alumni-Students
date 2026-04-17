from pymongo import MongoClient
from pymongo.errors import ServerSelectionTimeoutError, ConfigurationError, OperationFailure
import dns.resolver
import urllib.parse
import os
from dotenv import load_dotenv
import certifi

client = None
db = None
alumni_col = None
student_col = None
requests_col = None
job_col = None
db_connection_error = None


def connect_to_db():
    global client, db, alumni_col, student_col, requests_col, job_col, db_connection_error
    try:
        # Force load .env from the same directory as this file
        env_path = os.path.join(os.path.dirname(__file__), '.env')
        load_dotenv(env_path)

        # Use system DNS by default.
        # Optional override: set MONGO_DNS_SERVERS in backend/.env (comma-separated), e.g. "8.8.8.8,1.1.1.1"
        dns_servers = os.getenv("MONGO_DNS_SERVERS", "").strip()
        if dns_servers:
            resolver = dns.resolver.Resolver(configure=False)
            resolver.nameservers = [server.strip() for server in dns_servers.split(",") if server.strip()]
            if resolver.nameservers:
                dns.resolver.default_resolver = resolver

        # Prefer full URI from .env if provided. Supports mongodb:// and mongodb+srv://
        custom_uri = (os.getenv("MONGO_URI") or os.getenv("MONGODB_URI") or "").strip()

        # Fallback credentials when MONGO_URI is not provided
        username = os.getenv("MONGO_USERNAME", "bhwani")
        raw_password = os.getenv("MONGO_PASSWORD", "Bhwani123")

        if not custom_uri and raw_password == "your_actual_password_here":
            error_msg = "Configuration Error: Please update backend/.env with your actual MongoDB password."
            print(error_msg)
            db_connection_error = error_msg
            return

        if custom_uri:
            mongo_uri = custom_uri
            print("Attempting to connect to MongoDB using MONGO_URI from .env")
        else:
            password = urllib.parse.quote_plus(raw_password)
            mongo_uri = f"mongodb+srv://{username}:{password}@cluster0.qoyado9.mongodb.net/?appName=Cluster0"
            print(f"Attempting to connect to MongoDB as user: '{username}'")

        if "<db_password>" in mongo_uri:
            error_msg = "Critical Error: replace <db_password> in your Mongo URI."
            print(error_msg)
            db_connection_error = error_msg
            return

        # Set up connection arguments
        client_kwargs = {"serverSelectionTimeoutMS": 8000}
        
        # Only use certifi/SSL if connecting to Atlas or if explicitly requested
        if "mongodb+srv" in mongo_uri or "ssl=true" in mongo_uri.lower() or "tls=true" in mongo_uri.lower():
            client_kwargs["tlsCAFile"] = certifi.where()

        client = MongoClient(mongo_uri, **client_kwargs)
        db = client["alumni_portal"]
        alumni_col = db["alumni"]
        student_col = db["students"]
        requests_col = db["requests"]
        job_col = db["jobs"]

        # Test the connection
        client.server_info()
        print(f"MongoDB connection successful. Connected to database: '{db.name}'")

        count = student_col.count_documents({})
        print(f"Current Students in DB: {count}")

        try:
            alumni_col.create_index([("Skills", "text")])
        except Exception as e:
            print(f"Warning: Error creating text index: {e}")

        db_connection_error = None

    except OperationFailure as e:
        print("Authentication failed: check Mongo username/password or Atlas DB user.")
        print(f"Details: {e}")
        db_connection_error = f"Authentication Failed: {e}"
        client = None
        db = None
        alumni_col = None
        student_col = None
        requests_col = None
        job_col = None
    except (ServerSelectionTimeoutError, ConfigurationError) as e:
        print(f"Could not connect to MongoDB server: {e}")
        db_connection_error = f"Connection Failed: {e}"
        client = None
        db = None
        alumni_col = None
        student_col = None
        requests_col = None
        job_col = None


connect_to_db()
