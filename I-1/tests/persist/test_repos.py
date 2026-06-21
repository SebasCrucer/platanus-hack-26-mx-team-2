from ikarus.persist.db import connect, init_schema
from ikarus.persist.repos import ConnectionRepo, McpConnection
from ikarus.persist.secrets import SecretBox, generate_key

def _repo(tmp_path):
    conn = connect(str(tmp_path / "ikarus.db"))
    init_schema(conn)
    return ConnectionRepo(conn, SecretBox(generate_key()))

def test_save_connection_stores_ciphertext_not_plaintext(tmp_path):
    repo = _repo(tmp_path)
    repo.save(McpConnection(server_id="gmail", command="npx",
                            args=["-y", "gmail-mcp"], api_key="SECRET"))
    row = repo._conn.execute(
        "SELECT api_key_enc FROM mcp_connections WHERE server_id='gmail'").fetchone()
    assert row[0] != "SECRET"          # encrypted at rest

def test_list_never_returns_plaintext_key(tmp_path):
    repo = _repo(tmp_path)
    repo.save(McpConnection("gmail", "npx", ["-y", "gmail-mcp"], "SECRET"))
    listed = repo.list_public()
    assert listed[0]["server_id"] == "gmail"
    assert "api_key" not in listed[0]
    assert listed[0]["key_set"] is True     # only "configured", not the value

def test_decrypt_key_for_execution(tmp_path):
    repo = _repo(tmp_path)
    repo.save(McpConnection("gmail", "npx", [], "SECRET"))
    assert repo.api_key_for("gmail") == "SECRET"  # in-memory, for the real call
