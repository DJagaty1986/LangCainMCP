# Secrets Management Guide

## Overview

This guide describes how to securely manage secrets for the Sales Enablement AI application across different deployment environments.

## Secret Types

| Secret | Required | Description |
|--------|----------|-------------|
| `HUGGINGFACE_API_TOKEN` | Yes | Hugging Face API token for LLaMA-3 access |
| `SNOWFLAKE_ACCOUNT` | For prod | Snowflake account identifier |
| `SNOWFLAKE_USER` | For prod | Snowflake username |
| `SNOWFLAKE_PASSWORD` | For prod | Snowflake password |

## Environment-Specific Configuration

### Local Development

Use a `.env` file (never commit to version control):

```bash
# Copy the example file
cp .env.example .env

# Edit with your values
nano .env
```

### Docker/Docker Compose

Pass secrets via environment variables:

```yaml
# docker-compose.yml
services:
  backend:
    environment:
      - HUGGINGFACE_API_TOKEN=${HUGGINGFACE_API_TOKEN}
```

Run with:
```bash
export HUGGINGFACE_API_TOKEN=your_token
docker-compose up
```

### Streamlit Cloud

1. Go to your app settings
2. Navigate to "Secrets" section
3. Add secrets in TOML format:

```toml
HUGGINGFACE_API_TOKEN = "your_token"
SNOWFLAKE_ACCOUNT = "your_account"
SNOWFLAKE_USER = "your_user"
SNOWFLAKE_PASSWORD = "your_password"
```

### AWS

#### Using Secrets Manager

```python
import boto3
import json

def get_secret(secret_name):
    client = boto3.client('secretsmanager')
    response = client.get_secret_value(SecretId=secret_name)
    return json.loads(response['SecretString'])

# Usage
secrets = get_secret('sales-enablement/production')
snowflake_password = secrets['SNOWFLAKE_PASSWORD']
```

#### Using Parameter Store

```python
import boto3

def get_parameter(name):
    client = boto3.client('ssm')
    response = client.get_parameter(Name=name, WithDecryption=True)
    return response['Parameter']['Value']

# Usage
password = get_parameter('/sales-enablement/snowflake-password')
```

### Google Cloud

#### Using Secret Manager

```python
from google.cloud import secretmanager

def get_secret(project_id, secret_id):
    client = secretmanager.SecretManagerServiceClient()
    name = f"projects/{project_id}/secrets/{secret_id}/versions/latest"
    response = client.access_secret_version(request={"name": name})
    return response.payload.data.decode("UTF-8")

# Usage
password = get_secret('my-project', 'snowflake-password')
```

### Azure

#### Using Key Vault

```python
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient

def get_secret(vault_url, secret_name):
    credential = DefaultAzureCredential()
    client = SecretClient(vault_url=vault_url, credential=credential)
    return client.get_secret(secret_name).value

# Usage
password = get_secret('https://myvault.vault.azure.net/', 'snowflake-password')
```

### Heroku

Set config vars:

```bash
heroku config:set HUGGINGFACE_API_TOKEN=your_token
heroku config:set SNOWFLAKE_PASSWORD=your_password
```

## Secret Rotation

### Recommended Rotation Schedule

| Secret | Rotation Frequency |
|--------|-------------------|
| API Tokens | 90 days |
| Database Passwords | 90 days |
| Service Accounts | 180 days |

### Rotation Procedure

1. Generate new secret value
2. Update in secret manager
3. Deploy application with new secret
4. Verify application functionality
5. Revoke old secret

## Security Best Practices

1. **Never commit secrets to version control**
   - Use `.gitignore` for `.env` files
   - Scan commits for accidental secret leaks

2. **Use different secrets per environment**
   - Development, staging, and production should have separate credentials

3. **Limit secret access**
   - Use IAM policies to restrict who can access secrets
   - Audit secret access regularly

4. **Enable secret versioning**
   - Keep history of secret changes
   - Allow rollback if needed

5. **Use short-lived credentials when possible**
   - Implement token refresh mechanisms
   - Use temporary credentials for cloud resources

## Auditing

Enable audit logging for:
- Secret access events
- Secret modification events
- Failed authentication attempts

## Emergency Procedures

If a secret is compromised:

1. **Immediately rotate the compromised secret**
2. **Review access logs** to determine scope of exposure
3. **Notify security team** per incident response procedures
4. **Document the incident** for post-mortem analysis
