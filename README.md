# Zenix Ro Bot PRO

Admin dashboard + product manager + custom auto-replies + orders database + generic webhook.

## Run
Python 3.10+:
pip install -r requirements.txt
python app.py
Open http://localhost:5000

Default admin: admin / change-me-now
For live deployment set ADMIN_USER, ADMIN_PASS and SECRET_KEY environment variables.

## Webhook
POST /webhook
JSON: {"message":"দাম কত?"}
Response: {"reply":"..."}

## Platform integration
Facebook Messenger, WhatsApp and TikTok require their official APIs/webhooks and account permissions. This project deliberately does not include or store platform tokens. Add a platform-specific adapter that receives incoming text and sends the returned `reply` back through that platform's official API.

## Production security
Use HTTPS, strong admin credentials, webhook signature verification, rate limiting, CSRF protection and a proper deployment server before exposing it publicly.
