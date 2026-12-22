"""Create a local .env once, without replacing an existing configuration."""
from pathlib import Path
import secrets

root = Path(__file__).resolve().parents[1]
path = root / ".env"
password = secrets.token_hex(24)
content = (root / ".env.example").read_text(encoding="utf-8")
content = content.replace("REPLACE_WITH_A_RANDOM_ALPHANUMERIC_PASSWORD", password)
content = content.replace("SET_LOCAL_PASSWORD", password)
content = content.replace("REPLACE_WITH_AT_LEAST_48_RANDOM_CHARACTERS", secrets.token_hex(32))
try:
    with path.open("x", encoding="utf-8") as file:
        file.write(content)
except FileExistsError:
    raise SystemExit(".env already exists; no changes made") from None
print("Created .env with random local credentials")
