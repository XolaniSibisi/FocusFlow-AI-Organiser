import os
import json
import urllib.request
import urllib.error
from dotenv import load_dotenv

load_dotenv()

key = os.getenv("GEMINI_API_KEY", "").strip()
model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()

url = (
    f"https://generativelanguage.googleapis.com/v1beta/"
    f"models/{model}:generateContent"
)

payload = {
    "contents": [
        {
            "parts": [
                {
                    "text": "Reply with exactly: Gemini connection successful"
                }
            ]
        }
    ]
}

request = urllib.request.Request(
    url,
    data=json.dumps(payload).encode("utf-8"),
    headers={
        "Content-Type": "application/json",
        "x-goog-api-key": key
    },
    method="POST"
)

try:
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)

    print("SUCCESS!")
    print(result["candidates"][0]["content"]["parts"][0]["text"])

except urllib.error.HTTPError as error:
    print("HTTP ERROR:", error.code)
    print(error.read().decode("utf-8"))

except Exception as error:
    print("ERROR:", str(error))