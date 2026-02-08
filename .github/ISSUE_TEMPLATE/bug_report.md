---
name: Bug Report
about: Report a bug to help us improve
title: '[BUG] '
labels: bug
assignees: ''
---

**Describe the bug**
A clear and concise description of what the bug is.

**To Reproduce**
Steps to reproduce the behavior:
1. Load ontology with '...'
2. Call validator with '...'
3. See error

**Expected behavior**
What you expected to happen.

**Actual behavior**
What actually happened.

**Code Example**
```python
# Minimal code to reproduce
from ontology_firewall import OntologyValidator

validator = OntologyValidator("my.owl")
result = validator.validate(...)  # Bug occurs here
```

**Environment:**
 - OS: [e.g., Ubuntu 22.04]
 - Python version: [e.g., 3.11.5]
 - ontology-firewall version: [e.g., 0.1.0]
 - Installation method: [pip, source, docker]

**Ontology file** (if relevant)
Attach or paste relevant parts of your .owl file.

**Error message / Stack trace**
```
Paste full error message here
```

**Additional context**
Add any other context about the problem here.
