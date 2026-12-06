import os
from dotenv import load_dotenv
from appwrite.client import Client

load_dotenv()

endpoint = os.getenv("APPWRITE_ENDPOINT")
project_id = os.getenv("APPWRITE_PROJECT_ID")
api_key = os.getenv("APPWRITE_API_KEY")

if not endpoint:
    raise ValueError("APPWRITE_ENDPOINT is missing from .env")

if not project_id:
    raise ValueError("APPWRITE_PROJECT_ID is missing from .env")

if not api_key:
    raise ValueError("APPWRITE_API_KEY is missing from .env")

client = Client()

client.set_endpoint(endpoint)
client.set_project(project_id)
client.set_key(api_key)

print("✅ Appwrite connection configuration loaded successfully!")
print(f"Project ID: {project_id}")
print(f"Endpoint: {endpoint}")