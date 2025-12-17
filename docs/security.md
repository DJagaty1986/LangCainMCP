# Security Considerations

## Overview

This document outlines security best practices and considerations for deploying and operating the Sales Enablement AI application.

## Secrets Management

### Environment Variables

All sensitive configuration should be stored as environment variables, never in code:

```bash
# Required secrets
HUGGINGFACE_API_TOKEN=xxx
SNOWFLAKE_PASSWORD=xxx

# Never commit .env files to version control
.env
.env.local
.env.production
```

### Secrets in Production

For production deployments, use:

| Platform | Secret Management |
|----------|-------------------|
| Streamlit Cloud | Streamlit Secrets |
| AWS | AWS Secrets Manager or Parameter Store |
| GCP | Google Secret Manager |
| Azure | Azure Key Vault |
| Heroku | Config Vars |

### Rotating Secrets

- Rotate API keys and passwords regularly (every 90 days)
- Use different credentials for development and production
- Implement secret rotation automation where possible

## Data Protection

### PII Handling

The application includes automatic PII detection and redaction:

```python
# Patterns detected and redacted:
- Email addresses
- Phone numbers
- Social Security Numbers
- Credit card numbers
```

### Database Security

**Snowflake Best Practices:**
1. Use dedicated service accounts with minimal permissions
2. Enable network policies to restrict access
3. Use encrypted connections (HTTPS)
4. Enable audit logging

**Minimal Required Permissions:**
```sql
-- Create a role with read-only access
CREATE ROLE sales_ai_reader;
GRANT USAGE ON WAREHOUSE COMPUTE_WH TO ROLE sales_ai_reader;
GRANT USAGE ON DATABASE SALES_ENABLEMENT TO ROLE sales_ai_reader;
GRANT USAGE ON SCHEMA PUBLIC TO ROLE sales_ai_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA PUBLIC TO ROLE sales_ai_reader;
```

### Document Security

- Store sensitive documents in encrypted storage
- Implement access controls for document uploads
- Regularly audit indexed document metadata

## API Security

### Authentication

For production, implement:

```python
# API Key authentication
from fastapi import Security, HTTPException
from fastapi.security import APIKeyHeader

api_key_header = APIKeyHeader(name="X-API-Key")

async def verify_api_key(api_key: str = Security(api_key_header)):
    if api_key != settings.api_key:
        raise HTTPException(status_code=403, detail="Invalid API Key")
```

### Rate Limiting

Implement rate limiting to prevent abuse:

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.post("/api/v1/query")
@limiter.limit("10/minute")
async def query(request: Request):
    ...
```

### CORS Configuration

Restrict CORS in production:

```python
# Development
CORS_ORIGINS = ["*"]

# Production
CORS_ORIGINS = [
    "https://your-frontend-domain.com",
    "https://your-streamlit-app.streamlit.app"
]
```

### Input Validation

All inputs are validated using:
- Pydantic models with field constraints
- Custom guardrails for content filtering
- SQL injection prevention

## SQL Injection Prevention

The application prevents SQL injection through:

1. **Query Validation**: Only SELECT statements allowed
2. **Pattern Detection**: Blocks common injection patterns
3. **Template-Based Generation**: SQL built from safe templates

```python
# Blocked patterns
DANGEROUS_PATTERNS = [
    'DROP TABLE', 'DELETE FROM', 'UPDATE ',
    'INSERT INTO', 'ALTER TABLE', '--', ';--'
]
```

## Network Security

### TLS/HTTPS

Always use HTTPS in production:

```bash
# Nginx configuration example
server {
    listen 443 ssl;
    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
}
```

### Firewall Rules

Restrict access to backend services:

```bash
# Example: Only allow frontend to access backend
iptables -A INPUT -p tcp --dport 8000 -s frontend_ip -j ACCEPT
iptables -A INPUT -p tcp --dport 8000 -j DROP
```

## Logging and Monitoring

### Audit Logging

Log all significant events:

```python
# What to log
- User queries (sanitized)
- Agent decisions
- API calls
- Authentication attempts
- Errors and exceptions

# What NOT to log
- Full query results (may contain PII)
- Passwords or API keys
- Personal identifiers
```

### Log Retention

- Retain logs for compliance requirements (typically 90 days minimum)
- Store logs in secure, encrypted storage
- Implement log rotation

### Alerting

Set up alerts for:
- Authentication failures
- Unusual query patterns
- Error rate spikes
- System resource exhaustion

## Compliance Considerations

### GDPR

If handling EU user data:
- Implement data subject access requests
- Provide data deletion capabilities
- Document data processing activities

### SOC 2

For enterprise deployments:
- Implement access controls
- Maintain audit trails
- Regular security assessments

## Security Checklist

### Pre-Deployment

- [ ] All secrets stored in secure secret manager
- [ ] No hardcoded credentials in code
- [ ] .env files in .gitignore
- [ ] HTTPS configured
- [ ] CORS properly restricted
- [ ] Rate limiting enabled
- [ ] Input validation active
- [ ] PII detection enabled

### Post-Deployment

- [ ] Security headers configured
- [ ] Logging and monitoring active
- [ ] Backup procedures documented
- [ ] Incident response plan in place
- [ ] Regular security updates scheduled

## Vulnerability Reporting

If you discover a security vulnerability:

1. Do NOT create a public GitHub issue
2. Email security@your-company.com
3. Include detailed reproduction steps
4. Allow 90 days for remediation before disclosure

## Dependencies

Keep dependencies updated to patch security vulnerabilities:

```bash
# Check for outdated packages
pip list --outdated

# Update packages
pip install --upgrade package-name

# Use safety to check for known vulnerabilities
pip install safety
safety check
```
