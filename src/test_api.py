import os
from dotenv import load_dotenv
from apify_client import ApifyClient

load_dotenv()

client = ApifyClient(os.getenv("APIFY_API_TOKEN"))

me = client.user().get()

print("====================================")
print("✅ Connected to Apify!")
print("====================================")

print(me)