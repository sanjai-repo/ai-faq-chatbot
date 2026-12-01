# AI FAQ Chatbot (Python + OpenAI)

This chatbot answers customer questions **only from the business's own FAQ**, so it doesn't make things up. When it can't answer, it gives a polite handoff message and logs the question to `unanswered.csv`, so the owner knows what to add to the FAQ next.

The demo business is a fictional dental clinic, and its content is in `faq.md`.

## Features
- Retrieval step picks the 3 most relevant FAQ entries, then GPT writes a short, friendly answer
- Strict "answer from context or say UNKNOWN" prompt, which prevents invented prices or promises
- Logs unanswered questions so the FAQ keeps improving
- Demo mode works without an API key (returns the best-matching FAQ answer)
- One-file Flask app with a chat page at `/` and a JSON API at `POST /chat {"message": "..."}`

## Run it
```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
export OPENAI_API_KEY=sk-...           # optional, since demo mode works without it
export BUSINESS_NAME="BrightSmile Dental Clinic"
python app.py                          # http://127.0.0.1:5000
```
Try asking "do you take insurance?", "how much is whitening?" and "do you do braces?" (the last one should be logged as unanswered).

## Adapting it for a client
Replace `faq.md` with their Q&As, set `BUSINESS_NAME`, and embed the page in their site with an iframe. It can be hosted for free on Render or Railway.
Upsells: Telegram or WhatsApp channel, lead capture to Google Sheets, and embeddings for large document sets.

*I build custom AI chatbots. Contact me on Upwork/Fiverr.*
