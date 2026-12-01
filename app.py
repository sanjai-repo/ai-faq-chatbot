#!/usr/bin/env python3
"""
AI FAQ Chatbot: answers ONLY from the business's own FAQ file.

- Simple keyword retrieval picks the 3 most relevant FAQ entries
- OpenAI turns them into a friendly answer (or says it doesn't know)
- Unanswered questions are logged to unanswered.csv so the owner can extend the FAQ
- Demo mode (no API key): returns the best-matching FAQ answer directly

Run:
    pip install -r requirements.txt
    export OPENAI_API_KEY=sk-...        # optional
    python app.py                       # open http://127.0.0.1:5000
"""
import csv
import datetime as dt
import os
import re
from pathlib import Path

from flask import Flask, jsonify, request

BASE = Path(__file__).parent
FAQ_FILE = BASE / "faq.md"
LOG_FILE = BASE / "unanswered.csv"
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
BUSINESS = os.getenv("BUSINESS_NAME", "BrightSmile Dental Clinic")
FALLBACK = "I'm not sure about that. I've passed your question to our team, and they'll get back to you soon."
STOP = set("a an the is are do does i you we our your to of for in on and or can what how when where my me it with be at".split())


def load_faq(path: Path):
    """faq.md format:  'Q: question' line followed by 'A: answer' line(s)."""
    entries, q, a = [], None, []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("Q:"):
            if q:
                entries.append({"q": q, "a": " ".join(a).strip()})
            q, a = line[2:].strip(), []
        elif line.startswith("A:"):
            a.append(line[2:].strip())
        elif q and line.strip():
            a.append(line.strip())
    if q:
        entries.append({"q": q, "a": " ".join(a).strip()})
    return entries


def tokens(text: str):
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP}


def retrieve(question: str, faq, k: int = 3):
    qt = tokens(question)
    scored = []
    for e in faq:
        et = tokens(e["q"]) | tokens(e["a"])
        score = len(qt & et) + 2 * len(qt & tokens(e["q"]))  # question matches count more
        scored.append((score, e))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [e for s, e in scored[:k] if s > 0]


def log_unanswered(question: str):
    new = not LOG_FILE.exists()
    with open(LOG_FILE, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["timestamp", "question"])
        w.writerow([dt.datetime.now().isoformat(timespec="seconds"), question])


def answer(question: str, faq) -> str:
    context = retrieve(question, faq)
    if not context:
        log_unanswered(question)
        return FALLBACK

    if not os.getenv("OPENAI_API_KEY"):  # demo mode
        return context[0]["a"]

    from openai import OpenAI

    client = OpenAI()
    ctx = "\n\n".join(f"Q: {e['q']}\nA: {e['a']}" for e in context)
    resp = client.chat.completions.create(
        model=MODEL,
        temperature=0.2,
        messages=[
            {"role": "system", "content": (
                f"You are the friendly assistant for {BUSINESS}. Answer ONLY using the FAQ context. "
                "Keep it under 80 words. If the context does not contain the answer, reply exactly: UNKNOWN")},
            {"role": "user", "content": f"FAQ context:\n{ctx}\n\nCustomer question: {question}"},
        ],
    )
    text = (resp.choices[0].message.content or "").strip()
    if text == "UNKNOWN" or not text:
        log_unanswered(question)
        return FALLBACK
    return text


app = Flask(__name__)
FAQ = load_faq(FAQ_FILE)

PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>AI FAQ Bot</title>
<style>body{font-family:system-ui;max-width:520px;margin:40px auto}#log{border:1px solid #ddd;border-radius:8px;
height:380px;overflow:auto;padding:12px}.u{text-align:right;color:#0b5}.b{color:#333}input{width:78%;padding:8px}
button{padding:8px 14px}</style></head><body><h3>__BIZ__ - Ask us anything</h3><div id="log"></div>
<form id="f"><input id="q" placeholder="e.g. Do you accept insurance?" autocomplete="off"><button>Send</button></form>
<script>
const log=document.getElementById('log');
function add(t,c){const p=document.createElement('p');p.className=c;p.textContent=t;log.appendChild(p);log.scrollTop=1e9;}
document.getElementById('f').onsubmit=async e=>{e.preventDefault();const q=document.getElementById('q');
if(!q.value.trim())return;add(q.value,'u');const r=await fetch('/chat',{method:'POST',headers:{'Content-Type':'application/json'},
body:JSON.stringify({message:q.value})});q.value='';add((await r.json()).reply,'b');};
</script></body></html>"""


@app.get("/")
def home():
    return PAGE.replace("__BIZ__", BUSINESS)


@app.post("/chat")
def chat():
    msg = (request.get_json(silent=True) or {}).get("message", "").strip()[:500]
    if not msg:
        return jsonify(reply="Please type a question.")
    try:
        return jsonify(reply=answer(msg, FAQ))
    except Exception as exc:  # never show a stack trace to customers
        app.logger.exception(exc)
        return jsonify(reply=FALLBACK)


if __name__ == "__main__":
    app.run(debug=False, port=int(os.getenv("PORT", 5000)))
