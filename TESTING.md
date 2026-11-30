# Latest update test results

`cd backend; python -m pytest -q`: **144 passed in 14.20s** (isolated SQLite; providers mocked only in tests). This includes 9 new pricing/stock/tenant/keyless tests. One existing stock test now expects a missing named product to block a sale. `backend/pytest.ini` prevents pytest from collecting the standalone live-provider scripts as tests. `git diff --check` passed.

Frontend `npm ci` attempted; registry DNS resolution failed with EAI_AGAIN. Updated frontend typecheck, lint, Vitest and production build **not executed**. Docker not installed in the test environment, so Docker build and browser startup **not verified**. No live Sarvam/Groq credentials were used. Re-run on Windows as explained in README, including `docker compose up --build`, keyless onboarding, bill quote/sale, multi-item stock purchase, live voice and phone UI. Existing warnings/vulnerabilities in npm dependencies were not addressed by this feature patch; review `npm audit --omit=dev` and avoid indiscriminate `npm audit fix --force` before submission.

---

## Historical test notes from the input archive

Executed during the build: backend `python -m pytest -q` -> **135 passed**; frontend `npm run typecheck`, `npm run lint`, `npm run build` -> clean; `npm run test` -> **12 passed** (Vitest); a live-server HTTP smoke test (see IMPLEMENTATION_STATUS.md).
Executed by you earlier: `scripts\check_providers.py`, `scripts\test_voice_pipeline.py` (text and audio), all passing with live Sarvam + Groq.
**Please run locally (not exercised here):** microphone onboarding in a browser; a voice sale/expense/stock purchase on your phone; go offline (DevTools > Network > Offline), record, confirm, come back online; reload mid-confirmation to resume; WhatsApp/SMS share links on a phone; mobile layout; `scripts\test_voice_pipeline.py --audio` with an inventory sentence ("I bought 20 kilos of rice for 800 rupees").
Commands: backend (from `backend`): `python -m pytest -v` · frontend: `npm ci; npm run typecheck; npm run lint; npm run test; npm run build`.
