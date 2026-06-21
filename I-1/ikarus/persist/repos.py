"""Repositories over the SQLite schema. Keys are encrypted on save, never
returned to the UI (list_public exposes only key_set), decrypted in memory only
for the real upstream call (doc §7.7)."""
import json
from dataclasses import dataclass
from ikarus.persist.secrets import SecretBox

@dataclass(frozen=True)
class McpConnection:
    server_id: str
    command: str
    args: list[str]
    api_key: str = ""

class ConnectionRepo:
    def __init__(self, conn, secrets: SecretBox):
        self._conn = conn
        self._secrets = secrets

    def save(self, c: McpConnection) -> None:
        enc = self._secrets.encrypt(c.api_key) if c.api_key else ""
        self._conn.execute(
            "INSERT INTO mcp_connections (server_id, command, args_json, api_key_enc) "
            "VALUES (?,?,?,?) ON CONFLICT(server_id) DO UPDATE SET "
            "command=excluded.command, args_json=excluded.args_json, "
            "api_key_enc=excluded.api_key_enc",
            (c.server_id, c.command, json.dumps(c.args), enc))
        self._conn.commit()

    def list_public(self) -> list[dict]:
        rows = self._conn.execute(
            "SELECT server_id, command, args_json, api_key_enc "
            "FROM mcp_connections ORDER BY server_id").fetchall()
        return [{"server_id": r[0], "command": r[1], "args": json.loads(r[2]),
                 "key_set": bool(r[3])} for r in rows]

    def api_key_for(self, server_id: str) -> str:
        row = self._conn.execute(
            "SELECT api_key_enc FROM mcp_connections WHERE server_id=?",
            (server_id,)).fetchone()
        if not row or not row[0]:
            return ""
        return self._secrets.decrypt(row[0])
