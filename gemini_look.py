"""Analyze an image or PDF with Gemini instead of loading it into Claude's context.
Usage: python gemini_look.py <file> ["question"]
"""
import base64, json, mimetypes, os, sys, urllib.request, urllib.error, time

MODEL = os.environ.get("GEMINI_LOOK_MODEL", "gemini-3-flash-preview")
path = sys.argv[1]
question = sys.argv[2] if len(sys.argv) > 2 else "Describe este archivo en detalle: todo el texto visible, la estructura y lo importante."
key = os.environ.get("GEMINI_API_KEY")
if not key and os.name == "nt":  # sessions started before setx don't see the var
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
        key = winreg.QueryValueEx(k, "GEMINI_API_KEY")[0]
if not key:
    sys.exit("GEMINI_API_KEY not set")

mime = mimetypes.guess_type(path)[0] or "application/octet-stream"
data = base64.b64encode(open(path, "rb").read()).decode()
body: dict = {"contents": [{"parts": [
    {"inline_data": {"mime_type": mime, "data": data}},
    {"text": question},
]}]}
if os.environ.get("GEMINI_LOOK_THINKING"):  # e.g. "low": much faster for simple questions
    body["generationConfig"] = {"thinkingConfig": {"thinkingLevel": os.environ["GEMINI_LOOK_THINKING"]}}
payload = json.dumps(body).encode()
req = urllib.request.Request(
    f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
    data=payload, headers={"Content-Type": "application/json", "x-goog-api-key": key})

for attempt in range(4):  # 503 = Gemini overloaded, retry with backoff
    try:
        r = json.load(urllib.request.urlopen(req, timeout=180))
        break
    except urllib.error.HTTPError as e:
        err = e.read().decode()
        diaria = "per day" in err.lower()  # a daily quota won't recover in seconds: fail fast
        if e.code in (429, 500, 503) and attempt < 3 and not diaria:
            time.sleep(2 ** attempt * 3)
            continue
        sys.exit(f"Gemini error {e.code}{' (cuota diaria agotada)' if diaria else ''}: {err[:500]}")

print("".join(p.get("text", "") for p in r["candidates"][0]["content"]["parts"]))
