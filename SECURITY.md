# Security Policy

## Supported Versions

Currently supported versions for security updates:

| Version | Supported          |
| ------- | ------------------ |
| 1.0.x   | :white_check_mark: |
| < 1.0   | :x:                |

## Reporting a Vulnerability

We take security vulnerabilities seriously. If you discover a security issue, please follow these steps:

### 1. Do Not Open a Public Issue

Please **do not** open a public GitHub issue for security vulnerabilities.

### 2. Report Privately

Send an email to: **security@example.com** (replace with your actual security contact)

Include:
- Description of the vulnerability
- Steps to reproduce
- Potential impact
- Suggested fix (if any)

### 3. Response Timeline

- **Initial Response**: Within 48 hours
- **Status Update**: Within 7 days
- **Fix Timeline**: Depends on severity
  - Critical: 1-7 days
  - High: 7-14 days
  - Medium: 14-30 days
  - Low: 30-90 days

### 4. Disclosure Policy

- We will acknowledge receipt of your report
- We will investigate and validate the issue
- We will develop and test a fix
- We will release a security patch
- We will publicly disclose the vulnerability after the fix is released

## Security Best Practices

When deploying this system:

### Environment Variables
- **Never commit** `.env` files to version control
- Use strong, unique values for `SECRET_KEY` and `JWT_SECRET`
- Rotate API keys regularly

### API Keys
- Store API keys in environment variables
- Use separate keys for development and production
- Implement rate limiting for external API calls

### Database
- Use strong passwords
- Enable SSL/TLS for database connections in production
- Implement regular backups
- Use read replicas for scaling

### Authentication
- Implement JWT token expiration
- Use HTTPS in production
- Enable CORS only for trusted origins
- Implement rate limiting on authentication endpoints

### Dependencies
- Regularly update dependencies: `pip install --upgrade -r requirements.txt`
- Monitor for security advisories
- Use `pip-audit` to check for known vulnerabilities

### Docker
- Don't run containers as root
- Use specific image versions (not `latest`)
- Scan images for vulnerabilities
- Keep base images updated

### Monitoring
- Enable distributed tracing in production
- Monitor for unusual API usage patterns
- Set up alerts for failed authentication attempts
- Log security-relevant events

## Known Security Considerations

### LLM Prompt Injection
- User inputs are sent to LLMs
- Implement input validation and sanitization
- Monitor LLM responses for unexpected behavior

### API Rate Limiting
- Implement rate limiting to prevent abuse
- Use Redis for distributed rate limiting

### Data Privacy
- Traveler preferences may contain sensitive information
- Implement data retention policies
- Comply with relevant privacy regulations (GDPR, CCPA)

## Security Updates

Security updates will be released as patch versions (e.g., 1.0.1, 1.0.2).

Subscribe to releases on GitHub to be notified of security updates.

## Third-Party Dependencies

This project uses third-party services:
- **Groq API**: Review Groq's security policies
- **Gemini API**: Review Google's security policies
- **OpenSearch**: Keep updated with latest security patches
- **PostgreSQL**: Follow PostgreSQL security best practices

## Compliance

This system handles:
- User preferences (potentially PII)
- Travel booking information
- Payment information (points/cash)

Ensure compliance with:
- GDPR (if serving EU users)
- CCPA (if serving California users)
- PCI DSS (if handling payment cards)
- Industry-specific regulations

## Questions?

For security questions that are not vulnerabilities, open a GitHub issue with the `security` label.
