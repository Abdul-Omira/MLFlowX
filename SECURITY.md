# Security Policy

## Reporting a Vulnerability

We take security seriously. If you discover a security vulnerability in MLFlowX, please **do not** open a public GitHub issue. Instead:

### 🔒 Reporting Process

1. **Email**: Report to `abdulwahab.omira@gmail.com` with:
   - Description of the vulnerability
   - Steps to reproduce (if applicable)
   - Affected version(s)
   - Potential impact

2. **GitHub Security Advisory** (if applicable):
   - Use GitHub's private vulnerability reporting feature at [github.com/Abdul-Omira/MLFlowX/security/advisories](https://github.com/Abdul-Omira/MLFlowX/security/advisories/new)

### ⏱️ Response Timeline

- **Acknowledgment**: Within 48 hours
- **Investigation**: Within 1 week
- **Fix & Release**: We aim to release a patch within 30 days of confirmation
- **Disclosure**: Once a fix is available and deployed by users

### 🚫 What NOT to Do

- ❌ Do not publicly disclose the vulnerability on GitHub, Twitter, or social media
- ❌ Do not test on production systems without authorization
- ❌ Do not access or modify data that is not yours

### ✅ What We Appreciate

- ✅ Giving us time to patch and release
- ✅ Providing detailed reproduction steps
- ✅ Responsibly disclosing after a fix is released
- ✅ Being respectful and professional

---

## Security Best Practices for MLFlowX Users

### 🔐 Authentication

- Always set `MLFLOWX_API_TOKEN` for production deployments
- Use strong, randomly generated tokens (at least 32 characters)
- Rotate tokens periodically

### 🛡️ Network Security

- Run MLFlowX behind a reverse proxy (nginx, Apache, HAProxy)
- Use HTTPS/TLS in production
- Enable CORS only for trusted origins: `MLFLOWX_CORS_ORIGINS="https://yourdomain.com"`
- Restrict network access to the MLFlowX server

### 📊 Data Security

- Store sensitive credentials in environment variables or secret management systems
- Do not commit API keys, tokens, or passwords to version control
- Use encrypted storage for experiment artifacts and models
- Regularly audit access logs

### 🐳 Container Security

- Run MLFlowX in a restricted container with minimal privileges
- Use official or verified base images
- Scan images for vulnerabilities using tools like Trivy
- Keep dependencies up to date

### 🔧 Dependency Management

- Regularly update MLFlowX and its dependencies
- Monitor security advisories for Python packages
- Use tools like `pip-audit` or `safety` to check for known vulnerabilities

```bash
# Check for vulnerable dependencies
pip install pip-audit
pip-audit
```

---

## Security Features

MLFlowX includes several built-in security features:

| Feature | Configuration | Purpose |
|---------|---------------|---------|
| **Token Auth** | `MLFLOWX_API_TOKEN` | Protect API endpoints |
| **CORS** | `MLFLOWX_CORS_ORIGINS` | Prevent cross-origin attacks |
| **Rate Limiting** | `MLFLOWX_RATE_LIMIT` | Prevent DDoS attacks |
| **HTTPS** | Reverse proxy | Encrypt data in transit |

---

## Known Limitations

- MLFlowX currently does not include built-in encryption for data at rest
- Row-level access control is not yet available
- Audit logging is planned for future releases

---

## Acknowledgments

We appreciate the security community's efforts to help keep MLFlowX safe. Thank you to all researchers and users who have responsibly reported security issues.
