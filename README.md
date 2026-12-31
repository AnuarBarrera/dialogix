# DIALOGIX

> **Archived project.** DIALOGIX is no longer running or maintained. The code is published as a reference: no support, no security updates. Read [Known limitations](#known-limitations) before reusing it.

Multi-tenant SaaS platform that answered Gmail messages with Google Gemini and escalated to a person when needed. Django backend, React frontend, background jobs with RQ.

## Features

- **Multi-tenant**: data isolation, per-tenant usage limits and rate limiting
- **Gmail channel**: OAuth connection and Pub/Sub webhooks
- **AI replies**: intent analysis and response generation with Google Gemini
- **Escalation rules**: forward, reply or mark as read by domain, user or message reason
- **Accounts**: JWT authentication, email verification, subscription plans
- **Security middleware**: host validation, request limits, audit log, session timeout

## Structure

The backend follows Domain-Driven Design; each module has `domain`, `application`, `infrastructure` and `interfaces` layers.

| Path | Contents |
|---|---|
| `core/tenant_management/` | Tenants, users, plans, authentication |
| `core/conversation_management/` | Customers and conversations |
| `core/channel_integration/` | Gmail and message sending |
| `core/ai_processing/` | Gemini integration |
| `core/routing_escalation/` | Escalation rules |
| `core/shared/` | Events, sagas, middleware, audit, PII utilities |
| `frontend/` | React application |
| `autoscaler/` | Scales RQ workers with the queue size |
| `nginx/`, `ssl/`, `scripts/` | Deployment, TLS for PostgreSQL, backups |

## Running it locally

Requires Docker with Compose.

```bash
git clone https://github.com/AnuarBarrera/dialogix.git
cd dialogix
cp .env.example .env   # set at least SECRET_KEY, DB_PASSWORD and PII_ENCRYPTION_KEY
mkdir -p logs
docker compose up --build
```

- Application: `http://localhost:3001`
- Documentation: `http://localhost:8001`

To use Gmail you need your own Google Cloud project with an OAuth client and a Pub/Sub topic.

**The frontend only shows the "archived" page.** `frontend/src/App.js` was replaced when the project closed. The original screens are still in `frontend/src/pages/`, but you have to restore the routes to use them.

For production, `docker-compose.prod.yml` reads `.env.prod`. Replace `tu-dominio.com` and `203.0.113.10` in `nginx/prod/conf.d/dialogix.conf`, and generate your own certificates with `ssl/postgresql/generate-ssl-certs.sh`.

## Tests

They need PostgreSQL (set the `DB_*` variables) and a `logs/` folder:

```bash
pip install -r requirements.txt
mkdir -p logs
pytest
```

Known failures, all present before the project was archived:

- `ai_processing/tests/test_application.py`: 2 tests, without `GEMINI_API_KEY`
- `tenant_management/tests/test_interfaces.py`: 4 tests, outdated `create_user` call
- `tenant_management/tests/test_event_handlers.py`: 1 test, expects English text
- `test_host_header_security.py` (not collected by default): 3 tests

## Known limitations

- **Gmail OAuth tokens and channel credentials are stored unencrypted** in the database. Encrypt them before handling real accounts.
- Logs include users' email addresses.
- Some HTML responses in the OAuth callback insert values without escaping them.
- `docker-compose.prod.yml` publishes the PostgreSQL and Redis ports on every interface, and Redis starts without a password. Restrict them before deploying.
- Dependencies are from 2025 and may have known vulnerabilities.

## License

[Apache 2.0](LICENSE). Copyright 2025 Anuar Barrera. Third-party components are listed in [NOTICE](NOTICE).
