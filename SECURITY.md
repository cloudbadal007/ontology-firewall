# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 0.1.x   | Yes                |

## Reporting a Vulnerability

We take security seriously. If you discover a security vulnerability, please follow responsible disclosure:

### 1. Do NOT create a public GitHub issue

### 2. Contact us directly

Send details to the maintainer via GitHub or LinkedIn (links in README).

Include:
- Description of the vulnerability
- Steps to reproduce
- Potential impact
- Suggested fix (if you have one)

### 3. What to expect

- **Acknowledgment:** Within 48 hours
- **Initial assessment:** Within 5 business days
- **Fix timeline:** Depends on severity (Critical: 3 days, High: 7 days, Medium: 14 days, Low: 30 days)

## Scope

Security issues we are interested in:
- Remote code execution via ontology loading
- Injection attacks via validation inputs
- Unauthorized access to validation logic
- Denial of service attacks
- Information disclosure

## Best Practices When Using This Library

1. **Validate ontology sources** - Only load ontologies from trusted locations
2. **Sanitize user input** - Never pass unsanitized user input directly to the validator
3. **Use least privilege** - Restrict entity access when possible
4. **Enable audit logging** - Track all validation decisions
5. **Keep dependencies updated** - Regularly update this library and its dependencies
