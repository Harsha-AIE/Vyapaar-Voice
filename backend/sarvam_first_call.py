"""First Sarvam call: text-to-speech (bulbul:v4-flash) -> output.wav. Uses only the stdlib."""
import base64, json, os, pathlib, urllib.error, urllib.request

# Load ../.env if the key is not already in the environment (never printed).
env = pathlib.Path(__file__).resolve().parent.parent / ".env"
if "SARVAM_API_KEY" not in os.environ and env.exists():
    for line in env.read_text().splitlines():
        k, _, v = line.partition("=")
        if k.strip() == "SARVAM_API_KEY":
            os.environ[k.strip()] = v.strip()
key = os.environ.get("SARVAM_API_KEY")
if not key:
    raise SystemExit("SARVAM_API_KEY is not set")

body = json.dumps({
    "text": "नमस्ते! व्यापार वॉइस में आपका स्वागत है।",
    "language_code": "hi-IN",
    "model": "bulbul:v4-flash",
    "speaker": "simran_en_customer",
}).encode()
req = urllib.request.Request("https://api.sarvam.ai/text-to-speech", data=body, method="POST",
                             headers={"api-subscription-key": key, "Content-Type": "application/json"})
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
except urllib.error.HTTPError as e:
    raise SystemExit(f"HTTP {e.code}: {e.read().decode()[:300]}")
except urllib.error.URLError as e:
    raise SystemExit(f"Network error: {e.reason}")

out = pathlib.Path("output.wav")
out.write_bytes(base64.b64decode(data["audios"][0]))
print(f"OK request_id={data.get('request_id')} saved {out} ({out.stat().st_size} bytes)")
