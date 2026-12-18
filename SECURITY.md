# Security Policy

## Reporting a Vulnerability
Please open a private security advisory or contact the repository maintainers before disclosing vulnerabilities publicly.

## Production Hardening Checklist
- Set `DEBUG=False` and configure a strong `SECRET_KEY`.
- Restrict `ALLOWED_HOSTS` to explicit production domains.
- Enable HTTPS (`SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`).
- Use PostgreSQL (`DB_ENGINE=postgres`) with least-privilege credentials.

---
*Maintained as part of SparePartsIQ documentation.*
