# NTUA two-qubit NMR lab: for AI assistants and scripts

The lab's equipment is open to AI assistants (Claude, ChatGPT, Gemini, local agents) and scripts:

- **68 experiment cards** (L0 to L4, including the two-qubit use cases of every quantum-technology pillar) on one and two qubits, from the report «Από τα bits στα qubits»
- **simulators**: ideal, and a noise model of the machine (T1, T2*, pulse errors, readout)
- **a local AI professor** (runs on the lab PC; no cloud model)
- **the real machine**: SpinQ Gemini Mini Pro, two-qubit NMR (qubit 0 = ¹H, qubit 1 = ³¹P)

Two ways in: an **MCP server** (`/mcp`) for AI assistants, and a plain **HTTP API** (below; OpenAPI at `/openapi.json`).

## Who may do what

**For now the limits are off** (`LIMITS=off` in `.env`, the default): nobody is refused, uses are only counted, and
guests may send to the machine when the lab has switched it on. `LIMITS=on` brings back the table below.
A teacher can make a **personal link** `<BASE>/u/<token>` (page "Διδάσκων", or `python make_link.py "Name" [days]`
on the lab PC); opening it sets a cookie that names that person. No Google or GitHub account is needed.

| Caller | How | Limit |
|---|---|---|
| guest | nothing | a few model answers a day (FREE_QUESTIONS); no hardware |
| signed-in user | personal API token, made on the site under "Σύνδεση → API tokens" | USER_DAILY_QUOTA a day; may use the hardware |
| lab team | the team token (TEAM_TOKEN in the lab PC's `.env`) | no limit |

Free for everyone: cards, plans, card answers, simulators, machine status.
Counted: a model explanation 1, a "better answer" from the bigger model 3, a run on the machine 5.
The machine accepts jobs only when the lab has switched it on (HARDWARE_ENABLED=true).

## MCP server

Address: `<BASE>/mcp` (streamable HTTP). Send the token as `Authorization: Bearer <token>`.
If your assistant's connector form has no field for a header, use `<BASE>/mcp/k/<token>` and treat that address like a password.

Tools:

| Tool | What it does | Cost |
|---|---|---|
| `list_cards` | the experiment cards (optionally one rung) | free |
| `get_card` | one card: explanation, circuit, expected result, NMR limit, source quote | free |
| `ask_professor` | plan + answer from the cards; `explain`: local model's explanation; `deep`: bigger model | free / 1 / 3 |
| `simulate` | ideal vs noise model of the machine, with D (total variation distance) | free |
| `machine_status` | does the machine accept jobs, queue length | free |
| `submit_to_nmr` | queue a circuit on the real machine (simulated first) | 5, token needed |
| `get_nmr_job` | job status; when done, probabilities and D measured vs D model | free |
| `my_quota` | who you are and what is left today | free |

`<BASE>` is the lab PC's address on the NTUA network, port 8090: `http://<lab-pc-address>:8090`.
Assistants that run in the cloud (claude.ai, ChatGPT) need a public **https** address; the lab sets one up
(see "Reaching the lab from outside" in the lab's README) and publishes it.

### Connecting it

- **Claude Code**:
  `claude mcp add --transport http nmr-lab <BASE>/mcp --header "Authorization: Bearer <token>"`
- **Claude Desktop / claude.ai**: Settings → Connectors → Add custom connector → URL `<BASE>/mcp/k/<token>` (https address).
- **ChatGPT**: Settings → Connectors (developer mode) → Create → MCP server URL `<BASE>/mcp/k/<token>`, no authentication.
  For a custom GPT instead: Actions → Import from URL `<BASE>/openapi.json`, authentication "API key, Bearer".
- **Gemini CLI, Cursor, VS Code, other MCP clients**: an HTTP MCP server with URL `<BASE>/mcp` and the header
  `Authorization: Bearer <token>`, e.g. in an `mcp.json`:
  `{"mcpServers": {"nmr-lab": {"url": "<BASE>/mcp", "headers": {"Authorization": "Bearer <token>"}}}}`
- **Python** (the `mcp` package): `streamable_http_client("<BASE>/mcp", http_client=httpx2.AsyncClient(headers=...))`.

Then just ask your assistant, e.g. "Use the NMR lab to make a Bell state, simulate it, and run it on the real machine."

## Circuits

A list of gates on qubits 0 and 1:
`[{"g":"H","q":0},{"g":"CNOT","c":0,"t":1}]`. Gates: I X Y Z H S T, RX RY RZ (with `"theta"` in radians), CNOT, CZ, SWAP.
The machine allows up to 30 one-qubit and 10 two-qubit gates. Always simulate first.
The machine is an ensemble NMR device: it returns probabilities (from tomography), not single shots,
and its "entanglement" is pseudo-pure. Every card states its limit; please pass that on to your user.

## Plain HTTP API

| Call | What it gives | Cost |
|---|---|---|
| `GET /api/cards` | all cards | free |
| `POST /api/plan {"message": "..."}` | which cards answer the question, the rung, where it can run | free |
| `POST /api/ask {"message": "..."}` | instant answer from the cards (JSON) | free |
| `POST /api/run {"circuit": [...], "engine": "compare"}` | ideal vs noise model, with D | free |
| `POST /api/explain {"message": "..."}` | the small local model's explanation, streamed as plain text | 1 |
| `POST /api/explain {"message": "...", "deep": true, "prior": "<small answer>"}` | the bigger model's better answer | 3 |
| `POST /api/estimate {"message": "...", "deep": true}` | seconds the better answer will take | free |
| `POST /api/hw {"circuit": [...], "shots": 1024}`, then `GET /api/hw/{job_id}` | a run on the machine | 5 |
| `GET /api/me` | who you are, what is left today | free |

A stream that fails ends with a NUL character and the reason. 401 = sign in or token needed, 429 = today's limit is used up.

```
curl -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
     -d '{"message":"Πώς φτιάχνω κατάσταση Bell;"}' <BASE>/api/explain
```
