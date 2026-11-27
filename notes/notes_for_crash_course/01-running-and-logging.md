# 01 — Running the App & Watching What AI Agents Do

Date: 2026-11-06

---

## 1. Setting up and running the project

```powershell
npm install                          # install dependencies
npm run db:migrate; npm run db:seed  # create data.db and fill it with sample data
npm run dev                          # start dev server at http://localhost:5173
```

- `db:seed` runs [scripts/seed.ts](../scripts/seed.ts) to add sample users, courses and other data.
- In PowerShell 5.1, put `;` between commands. `&&` does not work there.

### Q: How do I stop `npm run dev`?
- Press **Ctrl+C** in the terminal that is running it.
- If it asks "Terminate batch job (Y/N)?", type `Y` and press Enter.
- You can also close the terminal with the trash-can icon.
- **Key idea:** a dev server keeps running until you stop it. An exit code that isn't 0 means it already stopped, usually because of an error.

---

## 2. The request logger (seeing exactly what the AI agent sends)

```powershell
npm run request-logger -- --force
```

- The `--` passes everything after it to the script, not to npm.
- The logger is a **proxy**. It sits between the coding agent (e.g. Copilot CLI) and the AI provider's API, and saves each request and response so you can study the system prompts, tool definitions and messages.
- Code: [request-logger/proxy.ts](../request-logger/proxy.ts). Docs: [request-logger/README.md](../request-logger/README.md).

### Problem: `[request-logger] upstream error: connect ETIMEDOUT 140.82.113.22:443`
**What it means**
- `ETIMEDOUT` means the connection attempt got no reply before the time limit.
- `140.82.113.x` is a GitHub address, so the logger is trying to reach the Copilot API.
- `:443` is the HTTPS port.

**Why it happens**
- On a company network, outbound traffic often must go through a **corporate proxy**.
- VS Code knows about that proxy. The logger's plain Node `https.request` does not.
- The logger only saves a log once a response comes back. When the connection fails, **nothing is logged**.

**Workaround: tell Node to use the proxy (Node 22.21+ / 24.5+)**
```powershell
$env:NODE_USE_ENV_PROXY = "1"
$env:HTTPS_PROXY = "http://proxy.company.com:8080"   # your real proxy URL
$env:NO_PROXY   = "localhost,127.0.0.1"
npm run request-logger -- --force
```
- To find the proxy URL: open VS Code Settings and search for `http.proxy`, run `netsh winhttp show proxy`, or ask IT.
- If you then get certificate errors, set `$env:NODE_EXTRA_CA_CERTS = "C:\path\to\corp-root.pem"`.
- `$env:` variables only last for the current terminal session.

**Other options:** use a network without these restrictions (home Wi-Fi or a phone hotspot), or read the tool's own logs (below).

---

## 3. Reading logs without the request logger

### Copilot Chat inside VS Code
| What | How |
|---|---|
| Output logs | **Ctrl+Shift+U** → choose **GitHub Copilot Chat** in the dropdown |
| More detail | **Ctrl+Shift+P** → `Developer: Set Log Level` → GitHub Copilot Chat → **Trace** (set it back to Info afterwards) |
| Full prompts and tool calls | **Ctrl+Shift+P** → `Show Chat Debug View` |

### Copilot CLI (a separate program; VS Code panels do NOT show its activity)
```powershell
copilot --log-level all --log-dir .\copilot-logs
```
- Default log folder: `C:\Users\<you>\.copilot\logs\`
- Session history (your messages, tool calls, results): `C:\Users\<you>\.copilot\session-state\`
- Show new log lines as they're written, from a second terminal:
  ```powershell
  Get-ChildItem .\copilot-logs | Sort-Object LastWriteTime | Select-Object -Last 1 | Get-Content -Wait
  ```
- Inside the CLI, `/session` shows details about the current session.
- These logs are helpful, but they are **not** the raw HTTP requests. Only the request logger captures those.

---

## Key takeaways
1. Long-running commands (dev servers, proxies) keep running until you stop them with **Ctrl+C**.
2. Read error messages closely. `ETIMEDOUT` plus an IP address and port tells you it's a network or proxy problem, not a bug in your code.
3. Every AI tool has its own place for logs. Find out where they are before you need them.
4. A proxy logger shows the real conversation between the agent and the model. That is the best way to learn how coding agents work.
