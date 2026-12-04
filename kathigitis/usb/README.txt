El Professor (El Professor) - USB package for the SpinQ portal PC
==================================================================

What it is
  The intro site and "professor" for the 2-qubit NMR machine. It runs NEXT TO the SpinQ portal
  on the same PC, on port 8090. It does not change the portal: hardware jobs go into the
  portal's normal queue as user "kathigitis" (portal on port 8000, as now).
  No cloud AI is used. The chat uses a local Ollama model if one is installed; without it
  the professor still answers from its cards (labelled "απάντηση χωρίς μοντέλο").

Install (once, about 2 minutes, no internet needed)
  1. Copy the folder "el-professor" from the stick to the PC, e.g. C:\el-professor
     (next to C:\spinq-portal; do not put it inside the portal folder).
  2. Right-click install.bat -> "Run as administrator".
     It uses the same Python 3.10 as the portal, installs the packages from the
     "wheels" folder, creates .env and opens port 8090 in the firewall.
  3. Start the portal as usual (its start.bat), then double-click start.bat here.
     It prints the address for students, e.g. http://<lab-pc-address>:8090

  To start it automatically: Win+R, shell:startup, put a shortcut to start.bat there
  (the portal's start.bat should already be there).

Settings (.env, open with Notepad; restart start.bat after editing)
  HARDWARE_ENABLED=true   students can send to the machine after a passing simulation.
                          Set false for simulators only.
  SPINQ_PORTAL_URL        the portal, http://127.0.0.1:8000 on this same PC.

Optional: the local model for the chat (Ollama)
  Default model: qwen3:1.7b (about 1.4 GB, fast on the i5). 4B models are about 3x slower.
  If the PC has internet:
     1. Install Ollama from https://ollama.com/download (Windows).
     2. In a Command Prompt:  ollama pull qwen3:1.7b
  If the PC has NO internet: on any other Windows PC with internet do steps 1-2, then copy
     OllamaSetup.exe and the folder %USERPROFILE%\.ollama\models to the stick.
     On the portal PC install OllamaSetup.exe and copy "models" into %USERPROFILE%\.ollama\
  Leave Ollama on its default address (127.0.0.1:11434): only this app talks to it.
  Even faster: ollama pull qwen3:0.6b and set OLLAMA_MODEL=qwen3:0.6b (weaker Greek).
  How answers work: the card answer appears at once; the model's short explanation
  (up to ~80 words) is written underneath, word by word.

If the chat says "απάντηση χωρίς μοντέλο" (no model)
  Double-click check.bat (with start.bat running). It shows, in order:
   1. whether Ollama is installed,  2. whether it runs on 127.0.0.1:11434,
   3. which models are installed,   4. what the professor sees,  5. one timed test question.
  The same is on the site: "Διδάσκων" page, with a "Δοκιμή μοντέλου" button.
  Usual fixes:
   - Ollama not running: start "Ollama" from the Start menu (it sits in the tray).
   - No model: in Command Prompt   ollama pull qwen3:1.7b
   - Too slow: the first answer loads the model (can take 1-2 min on this PC); the app now
     waits up to 180 s (OLLAMA_TIMEOUT in .env) and loads the model when start.bat starts.
     If it is still too slow:  ollama pull qwen3:0.6b  and set OLLAMA_MODEL=qwen3:0.6b
  Under each answer the site now prints the reason when the model was not used.

Better answer (bigger model)
  After the quick answer the site offers "Καλύτερη απάντηση (~N s)". It uses OLLAMA_MODEL_BIG
  (qwen3:4b; install with  ollama pull qwen3:4b ). It is given the cards, the small model's
  instructions and its answer. The time shown is learned from this PC's real speed after the
  first runs. One better answer runs at a time; the big model leaves memory 5 min after use.

Who may ask: free answers, sign-in, the team's hidden page
  - Cards, plans and simulators are free for everyone.
  - Guests get FREE_QUESTIONS model answers a day (default 5), then must sign in.
  - Signed-in users get USER_DAILY_QUOTA a day (default 60) and may send circuits to the machine.
    On the "Σύνδεση" page they can make API tokens for their own scripts or AI agents.
  - On the first start, the start.bat window prints two private things (also saved in .env):
      the hidden demo page  http://<this-PC>:8090/demo/<DEMO_KEY>   (no sign-in, no limits, for the team)
      the TEAM_TOKEN         for the team's scripts and agents (Authorization: Bearer ...), no limits
    Do not put them on the public page. To change one, edit .env and restart.
  - Sign-in buttons (GitHub, Google, NTUA/eduGAIN) appear once their keys are in .env
    (see the comments there). Until then everyone is a guest.
  - Agents: http://<this-PC>:8090/api/agents explains the calls.

Check that it works
  Open http://localhost:8090 on the PC:
  - "Πειράματα" -> Deutsch (C01) -> "Τρέξε στον προσομοιωτή", then "Στείλε στο SpinQ".
    The third column shows the machine's result and the index D next to the simulation.
  - "Για τον διδάσκοντα" shows whether the portal and the model are reachable.

Undo
  Close the start.bat window and delete the el-professor folder. The portal is not affected.
  Remove the firewall rule:  netsh advfirewall firewall delete rule name="El Professor"

Saved answers and bar charts (3 Dec)
  - Every model answer is saved in out\answer_cache.jsonl. The same question (also with different capitals or
    punctuation) is answered again at once from that file: the model is not run and it does not count against the quota.
    The page shows "⚡ αποθηκευμένη απάντηση" and the "Καλύτερη απάντηση" button says "άμεσα".
  - To fill it for all the suggested questions in one go, run prewarm.bat once (Ollama must be running; about
    100 questions, roughly 10-20 s each on the i5, so start it before leaving; it can be stopped and re-run).
    prewarm.bat --choices also does the "Και τώρα;" buttons, --deep also the better answers (slow).
  - After changing the model or the card texts, delete out\answer_cache.jsonl and run prewarm.bat again.
    ANSWER_CACHE=off in .env switches saving off.
  - Card pages show the ideal result as a bar chart (percent per outcome) under the "Αναμενόμενο" text; it follows
    the selected variant. Run results already had bars.
