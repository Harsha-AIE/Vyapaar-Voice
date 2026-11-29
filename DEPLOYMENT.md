# Deployment (not done / not verified)
Prototype is local, single-business, unauthenticated: do not expose publicly. A public demo needs auth + tenant isolation, HTTPS (microphone requires a secure context), a persistent database (PostgreSQL preferred), rate limiting and `CORS_ORIGINS` set. Audio URLs are relative (`/api/v1/audio/...`), so serve frontend and API from one origin or proxy `/api`.
