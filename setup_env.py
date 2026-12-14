from pathlib import Path
from secrets import token_urlsafe
p=Path('.env')
with p.open('x') as f:
    f.write(f'LAB_OPERATOR_TOKEN={token_urlsafe(32)}\nLAB_REVIEWER_TOKEN={token_urlsafe(32)}\n')
print('Created .env; keep both tokens private. Never commit it.')
