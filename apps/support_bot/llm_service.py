import json
import os
import re
import urllib.request
import urllib.error

SYSTEM_FAQ = """
You are ServiceHub Support Assistant. Answer concisely in plain English.
How ServiceHub works:
1. Users sign up with email and verify with a 6-digit code.
2. Providers post service listings with asking price, optional minimum price, and an approximate map area.
3. Customers browse nearby services and send lower price offers (one pending offer per customer per listing).
4. Providers accept or reject offers. Accepting creates a Booking and opens a private chat automatically.
5. Exact address is only shared inside the private chat after acceptance.
6. After completion, the customer marks the booking Completed and both parties can leave one rating/review (1-5).
7. Payments are cash on completion in v1.
""".strip()

def _call_llm(prompt: str, system_instruction: str = "", max_tokens: int = 350, json_mode: bool = False) -> tuple[str | None, str]:
    api_key = os.environ.get("FIREWORKS_API_KEY", "").strip()
    base_url = os.environ.get("FIREWORKS_BASE_URL", "https://api.fireworks.ai/inference/v1").rstrip("/")
    model = os.environ.get("FIREWORKS_MODEL", "accounts/fireworks/models/deepseek-v4p1-flash").strip()

    if not api_key:
        return None, "FIREWORKS_API_KEY is empty or missing in .env"

    url = f"{base_url}/chat/completions"
    messages = []
    if system_instruction:
        messages.append({"role": "system", "content": system_instruction})
    messages.append({"role": "user", "content": prompt})

    payload = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": 0.2,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"], ""
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="ignore")
        return None, f"HTTP {e.code}: {err_body[:180]}"
    except Exception as e:
        return None, str(e)

def improve_listing_draft(casual_text: str) -> dict:
    prompt = (
        "Rewrite this casual note into a professional ServiceHub listing. "
        "Do NOT invent prices or facts. Keep description under 2 sentences. "
        "Return a JSON object with keys: title, description, category "
        "(one of: plumbing, ac_repair, electrician, tutoring, cleaning, carpentry, other).\n"
        f"Note: {casual_text}"
    )
    raw, err = _call_llm(prompt, max_tokens=450, json_mode=True)
    if raw:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        cleaned = match.group(0) if match else raw.strip()
        try:
            parsed = json.loads(cleaned)
            return {
                "title": str(parsed.get("title", ""))[:140],
                "description": str(parsed.get("description", "")),
                "category": str(parsed.get("category", "other")),
                "mode": "ai",
                "error": "",
            }
        except json.JSONDecodeError:
            err = f"Non-JSON: {raw[:120]}"

    lower = casual_text.lower()
    cat = "other"
    for key, words in [
        ("ac_repair", ["ac", "air conditioner", "cooling", "gas refill"]),
        ("plumbing", ["pipe", "leak", "tap", "plumber", "sink", "drain"]),
        ("electrician", ["wire", "wiring", "mcb", "fan", "switch", "electric"]),
        ("tutoring", ["tutor", "teach", "math", "python", "coding", "class"]),
        ("cleaning", ["clean", "deep clean", "mop", "sofa", "kitchen"]),
        ("carpentry", ["wood", "door", "hinge", "wardrobe", "furniture"]),
    ]:
        if any(w in lower for w in words):
            cat = key
            break
    short_title = casual_text.strip().split(".")[0][:80].capitalize()
    return {
        "title": short_title or "Local Service Offering",
        "description": casual_text.strip().capitalize() + "\n\nPlease message via ServiceHub after booking to confirm exact location and timing.",
        "category": cat,
        "mode": "fallback",
        "error": err,
    }

def answer_support_question(question: str) -> dict:
    reply, err = _call_llm(question, system_instruction=SYSTEM_FAQ, max_tokens=250)
    if reply:
        return {"answer": reply.strip(), "mode": "ai", "error": ""}
    q = question.lower()
    if "offer" in q or "price" in q or "negotiate" in q:
        ans = "Open any service listing, enter your proposed price (must be above ₹0 and meet any hidden minimum), and click Send Offer."
    elif "chat" in q or "message" in q or "address" in q or "location" in q:
        ans = "Private chat opens automatically once a provider accepts your offer. Share exact addresses only inside that chat."
    elif "verify" in q or "email" in q or "code" in q:
        ans = "After signing up, enter the 6-digit verification code emailed to you on the /verify-code/ page."
    elif "pay" in q or "money" in q:
        ans = "In v1, payments are cash on completion directly between the customer and provider."
    else:
        ans = "Welcome to ServiceHub! Browse services, send price offers, chat privately once accepted, and leave reviews after completion."
    return {"answer": ans, "mode": "fallback", "error": err}
