# Update manifest
**Add:** backend/app/{config.py,services/*,schemas/*,prompts/*}, backend/scripts/*, backend/tests/{conftest.py,test_conversation.py,test_providers.py,test_voice_endpoint.py}, backend/.env.example, API_CONTRACT.md, ARCHITECTURE.md, TESTING.md, DEPLOYMENT.md, FILE_MANIFEST.md, .agent/*
**Replace:** backend/app/{main.py,db.py,finance.py,parser.py,conversation.py}, backend/tests/test_core.py, backend/requirements.txt, README.md, IMPLEMENTATION_STATUS.md, .env.example, .gitignore, src/{components/voice/VoiceAssistant.tsx, hooks/useVoicePartner.ts, i18n/{languages.ts,strings.ts}, pages/{Dashboard,Transactions,Settings}.tsx, services/{api.ts,httpClient.ts}, types/index.ts}
**Remove:** backend/sarvam_first_call.py (superseded by backend/scripts/test_tts.py)
**Preserve:** your .env files, backend/.venv, node_modules, the SQLite database, all other src files.
