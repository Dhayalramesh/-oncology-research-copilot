import os
from dotenv import load_dotenv

# Try to load .env
load_dotenv()
api_key = os.getenv("GROQ_API_KEY")

if api_key:
    print(f"✅ API key found! First 10 chars: {api_key[:10]}...")
    print(f"Total length: {len(api_key)} characters")
else:
    print("❌ No API key found")
    print("Current working directory:", os.getcwd())
    print("Does .env exist?", os.path.exists(".env"))
    
    # Try to read .env directly
    try:
        with open(".env", "r") as f:
            content = f.read()
            print("\n.env file content (first 50 chars):", content[:50])
            if "GROQ_API_KEY" in content:
                print("✅ GROQ_API_KEY found in file but not loading?")
            else:
                print("❌ GROQ_API_KEY not found in .env file")
    except Exception as e:
        print("Error reading .env:", e)
