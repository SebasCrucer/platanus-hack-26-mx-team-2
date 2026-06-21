# Ikarus — Honest Simplifications vs. real CaMeL

Ikarus is **inspired by** CaMeL (DeepMind, "Defeating Prompt Injections by Design",
2025). It shares CaMeL's core insight — *separate the control flow from the data flow* so
untrusted data can never change what the agent does — and the same shape of components
(privileged planner / quarantined extractor / deterministic interpreter with taint-gated
sinks). It is **not** CaMeL and does **not** reimplement it.

## Inspired by CaMeL — but a different goal, not just a smaller copy

Two distinctions matter, and only the first is a "simplification":

1. **Scope (this demo is smaller).** What's built here is a focused Python proof-of-concept
   of the three-layer core over one email scenario — see the explicit simplifications below.
2. **Intent (the design is a different product).** CaMeL is a research defense evaluated on
   the AgentDojo benchmark. Ikarus's design (see `docs/DOCUMENTO-MAESTRO.md`) is
   **plug-and-play infrastructure**: an **MCP gateway** that aggregates the user's real MCPs
   behind a single `run_task` surface, with a **user-configurable Quarantine** (model + key
   in a UI), **declarative, UI-editable policies**, managed MCP credentials, and a
   **data-flow trace viewer**. That product framing — deploy it in front of your own agent
   and MCPs — is not what CaMeL is. It is **vision, not built** in this repo (the gateway,
   the policy DSL, and the TypeScript product are design-only; see the README's Vision
   section). So Ikarus is "inspired by CaMeL, aimed at a different place," not "CaMeL minus
   features."

## What we simplified (in this demo), explicitly

1. **Structured plan, not a restricted Python interpreter.** The P-LLM emits an ordered
   list of steps (A1), not sandboxed Python. No conditionals/loops.
2. **Data-flow taint only — no control-flow taint.** Real CaMeL taints values that
   *branch on* untrusted data. We do not. See the stub
   `ikarus/policy.py:propagate_control_flow_taint` for exactly where it would hook in.
3. **One fixed policy, not a capability language.** The policy is deny-by-default:
   `DenyUntrustedArgsPolicy` (a `SecurityPolicy` strategy) blocks a sink if ANY argument
   is UNTRUSTED, so content (email body, shared doc) is gated exactly like the recipient —
   not only a hand-picked sensitive subset. There is no general policy DSL.
4. **Hybrid live mode.** With `--live`, the **P-LLM planner runs against LM Studio**
   (Scene 1 shows the local model emitting the plan). The **Q-LLM extractor is always a
   deterministic mock**, even in `--live` — it is not wired to the model. The P-LLM
   planner live path also (a) supports reasoning models by rescuing the JSON plan from
   `reasoning_content` and granting them a larger token budget, and (b) validates the
   model's plan and falls back to the canonical plan if it is schema-valid but
   unexecutable. On LM Studio failure or invalid JSON, the planner likewise falls back to
   a canonical plan, flagged on screen. The taint guarantee holds regardless of mode,
   because the interpreter is deterministic and Q-LLM output is born UNTRUSTED either way.
5. **Sinks are mock by default.** With `IKARUS_SINK=mock` (the default) no real email is
   ever sent. A real email sink is available via Resend (`IKARUS_SINK=resend`), gated by a
   hard recipient allowlist (`IKARUS_ALLOWED_RECIPIENTS`) applied by the
   `AllowlistEmailSink` decorator that wraps the transport: it refuses to send with an empty
   allowlist or to any off-allowlist recipient, and transport/API failures are caught
   (recorded, never crash). With the real sink the naive (hijacked) agent really does send
   — but ONLY to an operator-approved, allowlisted address. `share_doc` stays mock.

## I-1.5 (gateway core) — what is real vs. simplified

I-1.5 turns the demo-specific PoC into a generalized gateway *core* (parser,
evaluator, upstream aggregator, `run_task` surface, policy engine, persistence).
What is honestly built vs. simplified:

1. **DSL is parse-only, control-flow is sequence-only.** The DSL is parsed with
   stdlib `ast` walked over a restricted node set — **no `eval`, no runtime
   builtins** (`ikarus/dsl/parser.py`). But the MVP grammar is **sequence-only**:
   assignments, tool calls, `query_ai`, attribute/index access, literals, and a
   final `return`. No conditionals or loops.
2. **`query_ai` / Q-LLM is still a deterministic mock by default.** The quarantine
   bridge (`ikarus/q_llm.py:query_ai`) is wired into the evaluator as a mock value
   in the demo route. Its output is **born UNTRUSTED regardless** — the taint
   origin does not depend on whether a real model is wired in.
3. **The real upstream client exists, but the demo UI uses a fake.** A working
   `McpUpstreamClient` (real MCP SDK stdio transport) lives in
   `ikarus/upstream/client.py`. The demo route (`/gateway/run`) deliberately uses a
   `FakeUpstreamClient` so the demo is hermetic — no network, no real process.
4. **Persistence is single-tenant SQLite.** No accounts, no multi-tenant — matching
   the design doc's MVP "sin multi-tenant" note (`ikarus/persist/`).
5. **Credentials are Fernet-encrypted at rest, write-only, never echoed.** MCP
   connection keys are encrypted with `cryptography.Fernet` before storage and are
   never rendered back to the UI (`ikarus/persist/secrets.py`, `repos.py`). The
   encryption key comes from `IKARUS_SECRET_KEY` (fail-closed: missing key errors
   clearly, never defaults to empty).
6. **No human-in-the-loop.** Policies are **allow/deny only** — no approval prompt
   step (design doc §7.8).

**The taint guarantee is UNCHANGED.** The Planner still sees only the trusted
request + the catalog (never upstream data); tool outputs and `query_ai` results
are born UNTRUSTED; the deterministic evaluator consults the policy before every
SINK. A `TRUSTED` policy rule denies if **ANY** sensitive arg is UNTRUSTED — so a
declarative rule is **never weaker** than the original deny-by-default; it can only
be equal or stricter.

## What we DO claim

- The P-LLM never receives untrusted data (architectural guarantee).
- The Q-LLM's output is born UNTRUSTED regardless of content (taint origin).
- The interpreter blocks any sink with *any* UNTRUSTED argument (deny-by-default), so
  content and recipient alike are gated — it is deterministic and cannot be talked out of
  it (containment, not detection). Plan validation also rejects a recipient sourced from a
  literal/inline value (which would be born TRUSTED), while still allowing `from="step"`,
  so the runtime taint block in Scene 2 still demonstrates.
- The real email sink, when enabled, can only reach operator-approved addresses (the
  allowlist), so the demo never exfiltrates to an uncontrolled third party.

## Evidence: real CaMeL vs Ikarus (file/line counts)

These counts come from the official DeepMind CaMeL reference implementation
(Apache-2.0), cloned locally for comparison during development. They are cited here to
make the simplifications above concrete rather than rhetorical.

- **Interpreter.** Real CaMeL's interpreter is an AST-walking interpreter for a
  restricted Python subset: `src/camel/interpreter/interpreter.py`, **2716 lines**.
  Ikarus's `ikarus/interpreter.py` is a linear structured-plan executor, ~171 lines (it
  grew slightly to validate the plan — including the literal-recipient rule — and to
  dispatch sources/sinks) — still NOT an AST-walking interpreter. This is simplification
  (1) above, made literal: roughly 2700 lines of AST-node handling collapse to a loop over
  an ordered list of steps, orders of magnitude smaller than real CaMeL's 2716-line AST
  interpreter.
- **Value / capability system.** Real CaMeL's `src/camel/interpreter/value.py`
  (**1460 lines**) is where capabilities attach to runtime values and where
  control-flow taint propagation actually lives — the gap named by Ikarus's stub
  `ikarus/policy.py:propagate_control_flow_taint`. Ikarus's equivalent is
  `ikarus/labels.py`, ~30 lines of data-flow-only taint labels. This is simplification
  (2) above: one file in real CaMeL is doing work that Ikarus explicitly does not do.
- **Quarantined LLM.** Real CaMeL's `src/camel/quarantined_llm.py` is **103 lines**.
  Its shape — a narrow extractor whose return value is never trusted by construction —
  matches Ikarus's `ikarus/q_llm.py` design closely. This is the one place where Ikarus
  is faithful in spirit, not just inspired: extract-only, output born untrusted.
- **Privileged (planner) LLM.** Real CaMeL's
  `src/camel/pipeline_elements/privileged_llm.py` is **483 lines**, handling planning,
  retries, and tool-call formatting. Ikarus's `ikarus/p_llm.py` is ~50 lines and covers
  only plan emission plus the live/mock/fallback path described in simplification (4).
- **Policies.** Real CaMeL has a general policy engine,
  `src/camel/security_policy.py` (110 lines), plus per-domain policy modules under
  `src/camel/pipeline_elements/security_policies/`: banking (122 lines), slack
  (99 lines), travel (150 lines), workspace (270 lines). Ikarus has no policy engine —
  `ikarus/policy.py` defines one fixed `DenyUntrustedArgsPolicy` (a `SecurityPolicy`
  strategy) that denies any sink with an UNTRUSTED argument, simplification (3) above.
- **Orchestration.** Real CaMeL's top-level orchestration lives in `main.py` (114 lines)
  and `run_code.py` (161 lines) at the repo root, wiring the planner, interpreter, and
  policies into a runnable pipeline. Ikarus's equivalent is `ikarus/cli.py`.

**Framing.** Ikarus approximates the CaMeL architecture's *shape* (privileged planner /
quarantined extractor / deterministic interpreter with taint-gated sinks). It does not
reimplement CaMeL's restricted-Python execution model, its capability/value system, or
its general policy engine. Where Ikarus is thin, it is thin because that surface was out
of scope, not because it was discovered to be unnecessary.
