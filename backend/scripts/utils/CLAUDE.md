# backend/scripts/utils

One-off fixes and manual checks. Several use older demo accounts.

- `fix_all_passwords.py`: Resets demo users to their published demo passwords. Never run against production.
- `fix_password.py`: Resets one demo lecturer's password. Never run against production.
- `verify_chat.py`: Checks tutor chat on a running backend.
- `verify_dashboard.py`: Checks the dashboard on a running backend.
- `verify_module.py`: Checks register, login and profile on a running backend (port 8001).
- `verify_tutor_config.py`: Checks that the tutor's language model client is set up. Written for OpenAI.
