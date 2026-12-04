# How other people's AI assistants find the lab

An assistant can only use the lab after its user (or the assistant's maker) adds it. In practice people find it in five ways:

1. **MCP directories.** These are the "app stores" for AI tools. Clients such as VS Code and GitHub Copilot, and sites like Smithery and PulseMCP, read the official MCP Registry. A listing there is the main way to be found.
2. **Web search by the assistant.** When someone asks "where can I run a circuit on a real quantum computer?", assistants with web search read pages. `/llms.txt`, the "For AI" page, `/.well-known/mcp.json` and `robots.txt` (which lets them in) are on the public front for this.
3. **Buttons and links.** The "For AI" page has one-click "Add to VS Code / Cursor" buttons, and steps for Claude, ChatGPT and Gemini. Share that page in course pages, papers, talks and the bits-to-qubits repo.
4. **The official app directories of Anthropic and OpenAI.** The Claude Connectors Directory and the ChatGPT apps directory take applications. Both review the server, and both normally want OAuth sign-in and a privacy policy. Apply later, once the public front has been stable for a while.
5. **Word of mouth in research and teaching**: the EEF paper, NTUA pages, quantum-education mailing lists.

Nothing below has been submitted. Each needs Ioannis's OK, and most need his own account.

## Before submitting
- [ ] The public front runs on Boxd with https, and `https://dark-owl.boxd.sh/mcp` answers.
- [ ] A one-page privacy note on the site (what is logged: questions and answers without names; for signed-in users, the provider id and name).

## 1. Official MCP Registry (registry.modelcontextprotocol.io)
Free. It identifies you through GitHub, so the name `io.github.ioannis75/...` proves the listing is his.
```
# on any computer, once
brew install mcp-publisher        # or download it from github.com/modelcontextprotocol/registry/releases
cd kathigitis/listings
mcp-publisher validate            # check server.json against the current schema; update "$schema" if asked
mcp-publisher login github        # signs in as ioannis75
mcp-publisher publish
```
To update it, raise `"version"` and publish again.

## 2. Smithery (smithery.ai)
Sign in with GitHub → "Add server" → choose remote/URL → `https://dark-owl.boxd.sh/mcp`. It reads the tools by itself.

## 3. mcp.so, Glama (glama.ai/mcp), PulseMCP, mcpservers.org
Each has a "Submit" form. Paste the text below. PulseMCP also picks up the official registry automatically.

## Text for the listings
**Name:** NTUA two-qubit NMR quantum lab
**Short:** Run quantum circuits on a real two-qubit NMR quantum computer, with simulators and an AI professor.
**Long:**
A teaching lab at the National Technical University of Athens, open to AI assistants. It has a real two-qubit NMR quantum computer (SpinQ Gemini Mini Pro; ¹H and ³¹P spins), an ideal simulator, a noise model of the machine, and 49 experiment cards from the report «Από τα bits στα qubits», from the first qubit to Bell states, Deutsch, Grover and CHSH. A local AI professor explains each card in Greek or English.

The tools let your assistant find an experiment, simulate it, see how far the real machine's noise will move the result, and then queue it on the real machine and compare.

Free without an account: cards, simulators and a few explanations a day. Runs on the real machine need a free sign-in token.
**Tags:** quantum computing, NMR, education, physics, simulator, qubits, Greek
**Tools:** list_cards, get_card, ask_professor, simulate, machine_status, submit_to_nmr, get_nmr_job, my_quota
**Links:** site `https://dark-owl.boxd.sh`, docs `https://dark-owl.boxd.sh/llms.txt`, code `https://github.com/ioannis75/quantum-table`
