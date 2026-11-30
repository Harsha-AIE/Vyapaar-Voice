# Hackathon Docker deployment

From the root run `docker compose up --build`; open http://localhost:3000. Nginx serves the Vite production build and proxies all `/api/` requests to the FastAPI container. A health check gates frontend startup. A named volume stores the real SQLite database and generated signing key. No environment file or API keys are required. Onboarding works with taps and typing; use typed commands to demonstrate real business logic without providers. Docker build not executed in the patch environment. See README for optional provider configuration and local verification.

---

# Deployment (not done / not verified)
Set `APP_ENV=production`, a strong `SECRET_KEY`, `CORS_ORIGINS`, and serve the frontend and `/api` from one HTTPS origin (the microphone needs a secure context; audio URLs are relative). Use PostgreSQL via `DATABASE_URL` (untested; models are portable, but the startup upgrade `db._upgrade` uses SQLite-compatible `ALTER TABLE ADD COLUMN`). Rate limiters and the audio store are in-process: run a single worker or move them to a shared store. Tokens are stateless (no server-side revocation). Add OTP-based PIN reset before real customers. Back up the database before every upgrade.
