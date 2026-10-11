# DAY 0 - START HERE (written for a complete beginner)

You have a folder called `adaptive-cache`. It already contains the full folder structure, every `.md` file in the right place, the blueprint, the rules for Claude, and 13 ready-made prompts in the `prompts/` folder. You do NOT need to create any of those yourself.

Do the steps in order. Do not skip. Windows commands are shown; Mac/Linux notes are in brackets.

---
## STEP 1. Install the tools (one time, about 30-40 minutes)
Install each, accept defaults unless noted. Restart the laptop after installing all.
1. **VS Code** (code editor): search "download VS Code", official site code.visualstudio.com.
2. **Git** (saves versions of your work): search "Git for Windows", git-scm.com. [Mac: `xcode-select --install`]
3. **Python 3.11 or newer**: python.org -> Downloads. **On the first installer screen, tick "Add python.exe to PATH".** [Mac: python.org installer]
4. **Go (latest stable)**: go.dev/dl -> the Windows installer. [Mac/Linux: same page]
5. **Docker Desktop**: docker.com -> Docker Desktop. It may ask you to enable WSL 2; follow its prompts. If it gives trouble, skip it for now and tell Claude in Unit 0 ("Docker postponed until Unit 12"); you will not need it before then.

## STEP 2. Put the folder on your laptop and open it in VS Code
1. Unzip the starter kit (right click the zip -> Extract All). Move the `adaptive-cache` folder somewhere simple, for example `C:\Projects\adaptive-cache` (avoid OneDrive/Desktop-synced folders).
2. Open VS Code -> **File -> Open Folder** -> choose `adaptive-cache` -> "Yes, I trust the authors".
3. On the left you will see: `cache`, `data`, `deploy`, `docs`, `ml`, `prompts`, `results`, `scripts`, `sim`, `tools`, `README.md`, `DAY0_START_HERE.md`. That is the project structure from the blueprint. Do not rename anything.
4. Install two VS Code extensions: click the squares icon on the left (Extensions), search and install **Python** (Microsoft) and **Go** (Go Team at Google).

## STEP 3. Open the terminal and check everything works
1. In VS Code: **Terminal -> New Terminal**. A panel opens at the bottom. You type commands here.
2. Type each line, press Enter, and check you get a version number (not an error):
```
git --version
python --version
go version
docker --version
```
   - `python` not found? Try `py --version`, and use `py` instead of `python` everywhere below.
   - Any command "not recognized"? Close VS Code completely, reopen, try again. Still failing -> reinstall that tool.
   - `docker --version` failing is OK for now (see Step 1.5).
3. Tell Git who you are (one time):
```
git config --global user.name "Your Name"
git config --global user.email "your-email@example.com"
```

## STEP 4. Save the first version with Git
In the same terminal:
```
git init
git add -A
git commit -m "day0 scaffolding"
```
You should see "files changed". Now your starting point is saved.

## STEP 5. Generate the context packet for Unit 0
```
python tools/make_context_packet.py --unit 0
```
You should see: `wrote .context/packet_0.md (... tokens ...)`. That file is what you will attach to Claude. (If you see "Blueprint not found", check that `docs/blueprint/PROJECT_BLUEPRINT.md` exists.)

## STEP 6. Open Claude on the NEW account and send MESSAGE 1
1. Start a **new chat**.
2. **Attach 2 files** (paperclip icon): `docs/blueprint/PROJECT_BLUEPRINT.md` and `docs/AMENDMENTS.md`.
3. **Paste** the entire contents of `prompts/01_master_prompt_FIRST_MESSAGE.txt` as the message text. (Open the file in VS Code, press Ctrl+A, Ctrl+C, paste into the chat.) Send.
4. Claude must reply with ONLY: a 10-line summary of the rules, 5 situations where it will stop and ask you, and the list of files it expects at each session. If it starts building something, reply: `Stop. Do only the "FIRST ACTION NOW" from my message.`
5. If the reply looks right, continue.

## STEP 7. Send MESSAGE 2 (starts Unit 0)
1. In the **same chat**, attach `.context/packet_0.md`. (Hidden folder? In VS Code you can see `.context` in the left panel; right-click -> Reveal in File Explorer to find it.)
2. Open `prompts/00_UNIT0_start_message.txt`. **Edit the bracket** `[WINDOWS 10/11 | MAC | LINUX - EDIT THIS]` to your OS. Copy everything, paste into the chat, send.
3. Claude will do STAGE 1 (read-back, teaching, 3 check questions, files needed) and STOP.
4. Answer the 3 check questions, paste the files it asks for, and type: `GO PLAN`.

From here you follow the loop in `docs/CLAUDE_WORKFLOW_PROTOCOL.md`, section 11.1. The short version:
```
GO PLAN  ->  GO IMPLEMENT 1  ->  (you run the commands)  ->  RESULT 1: <paste the terminal output>  ->  GO IMPLEMENT 2 ...
->  GO VERIFY  ->  paste prompts/04_checkpoint.txt with your evidence  ->  save the files Claude generates  ->  commit and tag
```

---
## HOW TO DO COMMON THINGS IN VS CODE
- **Create a file Claude gives you:** in the left panel right-click the correct folder -> New File -> type the exact name Claude gave (including path, for example `cache/internal/store/store.go`) -> paste the code -> **Ctrl+S**.
- **Run a command:** type it in the terminal panel, press Enter.
- **Copy terminal output to paste to Claude:** select the text with the mouse, press Ctrl+C (or right-click -> Copy). Paste the FULL output, including errors.
- **Save a version after each working step:**
```
git add -A
git commit -m "short description of what you did"
```
- **Tag a finished unit (Claude will tell you the name):** `git tag phase-0`

## WHERE EACH FILE LIVES AND WHO UPDATES IT
| File | What it is | Who updates it |
|---|---|---|
| `docs/blueprint/PROJECT_BLUEPRINT.md` | The master plan. **Never edit.** | nobody |
| `docs/AMENDMENTS.md` | Fixes to the plan (already filled) | you, when Claude proposes and you approve |
| `docs/CLAUDE_RULES.md` | Rules for Claude (already filled) | you, rarely |
| `docs/STATE.md` | Where the project is right now (1 page) | Claude writes, you replace the file |
| `docs/decision-log.md` | Every decision and bug fixed | Claude drafts, you append |
| `docs/experiment-log.md` | Every experiment you run | you (Claude drafts lines) |
| `docs/checkpoints/phase-X.md` | Proof a unit is finished | Claude writes, you save |
| `docs/REFERENCES.md` | Verified papers | filled in Unit 1 |
| `docs/learning/` | Your study notes | Claude drafts, you rewrite parts |
| `results/KEY_RESULTS.md` | Confirmed numbers | Claude drafts rows, you append |
| `results/ENVIRONMENT.md` | Your laptop specs | you, in Unit 0 |
| `prompts/` | Copy-paste prompts (numbered) | nobody |
| `.context/` | Generated packets (not saved in git) | the script |

## WHICH PROMPT WHEN
| Situation | File in `prompts/` |
|---|---|
| Very first message (Step 6) | `01_master_prompt_FIRST_MESSAGE.txt` |
| Start Unit 0 (Step 7) | `00_UNIT0_start_message.txt` |
| Start any later unit | `02_phase_prompt_template.txt` (fill the [BRACKETS]) |
| New chat in the middle of a unit | `03_fresh_chat_reset.txt` |
| Unit finished | `04_checkpoint.txt` |
| Test failed or code broke | `05_debug_failed_test.txt` |
| Numbers look weird | `06_suspicious_result.txt` |
| Closing a chat before the unit ends | `07_save_session.txt` |
| After a unit passes | `08_learning_notes.txt`, then `09_examine_me.txt` |
| Claude mentions a paper | `10_verify_reference.txt` |
| Before writing the paper | `11_claim_audit.txt` |
| After every 3rd unit | `12_drift_audit.txt` |

Before each new unit run: `python tools/make_context_packet.py --unit X` (X = 1, 2, 3, 4, 5A, 5B, 6, 7, 8A, 8B, 9, 10, 11A, 11B, 12, 13, 14, 15, 16). List them with `python tools/make_context_packet.py --list`.

## IF SOMETHING GOES WRONG
- **Claude on the new account knows nothing about earlier chats.** That is expected. Everything it needs is in the packet and the files.
- **Claude starts writing code for later units or skips the stages:** reply `Stop. Follow docs/CLAUDE_RULES.md R1 and R2. Redo the current stage only.`
- **Claude says "tests pass" but you did not run anything:** reply `You have no output from me. Mark it [NOT-RUN].`
- **Chat gets long or confused:** use `07_save_session.txt`, save the result into `docs/STATE.md`, commit, then start a new chat with `03_fresh_chat_reset.txt`.
- **You are stuck on setup:** paste the exact error text to Claude and say which step you are on.
