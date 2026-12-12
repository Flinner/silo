<div align="center">

![silo — many accounts, any history, every agent CLI sandboxed with bubblewrap](assets/banner-v2.png)

**One Python file. A simple terminal menu for accounts, histories and settings. Every agent CLI in its own bubblewrap sandbox.**

[![Python](https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Version](https://img.shields.io/badge/version-0.6.0-blue)](https://github.com/flinner/silo/blob/main/silo)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Sandbox](https://img.shields.io/badge/sandbox-bubblewrap-orange)](https://github.com/containers/bubblewrap)
[![Platform](https://img.shields.io/badge/platform-linux-lightgrey)](#limitations)
[![No sudo](https://img.shields.io/badge/sudo-never-red)](#why)

[Install](#install) ·
[Quick start](#quick-start) ·
[Terminal menu](#terminal-menu) ·
[Commands](#commands) ·
[Configuration](#configuration) ·
[Brokers](#brokered-access-ssh-gpg-gh) ·
[How it works](#how-it-works) ·
[Limitations](#limitations)

</div>

---

```console
$ silo ls -a
  Tool      Profile    Login                      Account              Background
  claude    main       main                       me@university.edu    daemon running
  claude    work       work                       me@company.com       -
  claude    research   main                       me@university.edu    -
  codex     main       main                       me@example.org       -
  codex     scratch    scratch (not logged in)    -                    -

$ silo work                     # claude, logged in as work, sandboxed
$ silo main --bg 'fix CI'       # a background agent on the other account, at the same time
$ silo work --login main -c     # continue work's conversation on the main account
$ silo-codex main               # codex, same sandbox rules
```

**A profile is a history; a login is an account.** Each profile is a separate
`CLAUDE_CONFIG_DIR` / `CODEX_HOME` holding its sessions, so any number run
side by side. Logins are stored apart from profiles and picked independently:
several profiles can share one login, and one profile's history can be
continued under any login (handy when an account hits its limit). Every run is wrapped in [bubblewrap](https://github.com/containers/bubblewrap):

- your home is **empty** — only the working directory, the profile and paths
  you choose exist, plus your tools and git identity read-only;
- logins, other profiles and secrets are **never there**, not even read-only;
- the other agent is there too when the profile has it: in `silo work`, claude can
  run codex as `codex/work` with that profile's login, and the other way round;
- `ssh`, `gpg` and `gh` work, but through **brokers on the host**: the agent
  uses your keys and tokens without ever being able to read them.

## Why?

Agent CLIs run arbitrary shell commands with your full user rights, and
juggling accounts means copying credential files around. `silo` fixes both
with no root, no containers and no system service:

| | |
|---|---|
| **No sudo, ever** | Unprivileged user namespaces via `bwrap`. Nothing to install system-wide beyond the packages below. |
| **Accounts side by side** | One config dir per profile, any login per run. `silo work` and `silo main` run concurrently; claude sessions in different profiles can still list and message each other. |
| **Empty home** | The sandbox starts from an empty home. You map back what the agent needs; everything else, from browser profiles to `~/.aws`, simply isn't there. |
| **Brokered keys** | `ssh`/`scp`/`git push` to hosts you allow, `gpg` signing through your agent, allowlisted `gh` subcommands with your token — none of the secrets enter the sandbox. |
| **Polite by default** | Runs at `nice 10` and idle IO priority; an optional memory cap (a systemd user scope) covers the agent and everything it spawns. |
| **Long-lived agents work** | Background agents (`--bg`), their daemon and Remote Control keep working across runs. |
| **Any CLI** | claude and codex are built in; another agent CLI is one table entry. |

## Install

`silo` is one file. Download it, read it if you like, and put it on your `PATH`:

```bash
curl -fLo ~/.local/bin/silo https://raw.githubusercontent.com/flinner/silo/main/silo
chmod +x ~/.local/bin/silo
ln -s silo ~/.local/bin/silo-codex      # optional: codex by default
ln -s silo ~/.local/bin/silo-omp        # optional: omp (oh-my-pi) by default
```

Or keep a git checkout and update with `git pull`:

```bash
git clone https://github.com/flinner/silo ~/.local/share/silo
ln -s ~/.local/share/silo/silo ~/.local/bin/silo
```

Requirements: Linux, `bwrap`, Python 3.9+ with `click`, `rich` and
`prompt_toolkit` (silo tells you if one is missing):

```bash
sudo pacman -S bubblewrap python-click python-rich python-prompt_toolkit          # Arch
sudo apt install bubblewrap python3-click python3-rich python3-prompt-toolkit    # Debian/Ubuntu
sudo dnf install bubblewrap python3-click python3-rich python3-prompt-toolkit    # Fedora
```

**Updates.** `silo check-update` tells you when a newer version exists and
`silo update` installs it in place, after checking the download compiles
(a git checkout is told to `git pull` instead).
Normal commands check at most once a day — configurable with
`check_updates = "ask" | "always" | "never"` (`ask` only prints a hint,
`always` installs, `never` stays offline).

## Quick start

Run `silo` to open the menu, press `n` to create a profile, and choose
Claude or Codex. Pick an existing account or create and authenticate a new one.
Select the profile, then **Launch**.

Direct commands remain available:

```bash
silo claude --profile=work --login=work
silo codex --profile=research --login=main
silo claude --profile=research --login=main -c
silo status -a
```

```console
$ silo status -a
main claude  me@university.edu
  Max 20x · ~$200/mo list · since Jan 28 2026
  5h        ▀▀▀▀▀▀▀▀▀▀▀▀▀▀  29%  slow -22%               2h 27m
  7d        ▀▀▀▀▀▀▀▀▀▀▀▀▀▀  80%  fast +64% · out in 1d   5d 19h
  7d Opus   ▀▀▀▀▀▀▀▀▀▀▀▀▀▀ 100%  used up                 5d 19h
main codex  me@example.org
  Plus · ~$20/mo list · paid until Nov 17 2026
  5h        ▀▀▀▀▀▀▀▀▀▀▀▀▀▀   0%  new window              4h 59m
  7d        ▀▀▀▀▀▀▀▀▀▀▀▀▀▀  12%  on pace                 5d 23h
bars: top = used, bottom = time gone
```

Under each login: its plan, the plan's list price (what you pay may differ —
taxes, region, discounts) and its dates. Claude reports only when the
subscription started (no billing period or renewal date), shown as "since";
codex reports when it is paid until, read from the login token and marked
stale once past, until a run refreshes the token.

Each bar is two in one row of half blocks: the top half (green, yellow, red)
is how much you have used, the bottom half (grey) how much of the window has
passed — a top bar running ahead of the bottom one means you are fast.
The pace column compares the two (within 10
points is "on pace") and, when you are fast, says when the limit runs out at
your average rate so far. One heading per login and a bar that shrinks with the
terminal keep it readable in a narrow window. Answers are cached for a minute;
when the endpoint rate-limits, the last answer is shown with its age.

`status` asks the same endpoints claude's `/usage` and codex's limit display
use. It never refreshes a token (that would race the tool's own refresh); an
expired one says so, and the next run of any profile with that login renews it.

`silo init` walks through six steps: **logins** (if claude or codex is logged
in, import it as a login, with a profile of the same name if none exists), **filesystem** (extra writable and read-only paths,
your PATH tools, git config), **brokered access** (SSH key names and allowed hosts,
gpg, gh), **hidden paths**, **resources** (nice, IO priority, memory) and
**updates** (whether to check automatically). Tab completes paths, keys and
hosts; Enter keeps the current answer; bad answers are asked again. Change a
single setting later with `silo config KEY VALUE`.

silo refuses to run from your home directory itself, since the working
directory is mounted read-write. Run it from a project directory.

## Terminal menu

Run `silo` or `silo tui` in an interactive terminal. The menu uses Python's
built-in `curses`; no additional package is needed. `silo codex tui` puts
Codex profiles first.

- **Profiles:** ←→ picks the profile, `n` creates one. A profile keeps one
  account per agent, and every agent joins its sandbox with that account, so
  claude can run codex (and the other way round) under the accounts you chose.
- **Start:** the first rows run claude, codex or a shell in the profile; Enter
  launches, or resumes a session that is still running.
- **Accounts:** each agent's logins are listed with their usage; ✓ marks the
  profile's account and Enter on another login switches to it. Press `a` to add
  a login, `m` to authenticate, rename or delete one.
- **Settings:** press `s` to edit every supported setting. Booleans and choices
  use menus; paths and permissions use editable lists and tables. Press `s`
  to save, `r` to reset one setting, or `R` to reset all. Escape cancels;
  unsaved changes require confirmation before being discarded.

Press Escape to go back or `q` on Profiles to quit. Authentication and agent
launches use the normal terminal; press Enter after they finish to return to
the menu. Deleting a profile removes its history and keeps its account.

Settings use the same schema, defaults and validation as `silo config` and
`init`. Saves are atomic, preserve unknown configuration fields, and detect
conflicting edits made while the settings menu is open. Environment overrides
apply to agent launches and are not written into the configuration file.

## Commands

Run `silo [claude|codex|omp] [--profile NAME] [--login NAME] [TOOL ARGS...]`.
Both `--profile=NAME` and `--login=NAME` also work.
The tool defaults to Claude. The profile defaults to the login name, or `main`
when neither flag is given. The login defaults to the profile's saved account
(or its own name); `--login` overrides it for this launch. For example:

```sh
silo                              # open the terminal menu
silo codex                        # Codex, main account and history
silo claude --login work          # work account and history
silo claude --profile research --login main -c
silo codex --profile research --login work exec 'review changes'
```

When using named flags, agent arguments pass through directly. Use `--` to
pass a literal `--login` or `--profile` flag to the agent. The login and history
must already exist (`login add` / `new`).
Management commands also accept a tool prefix, such as `silo codex ls` or
`silo codex new research --login work`. Existing profile-first commands and
`--tool` remain supported.

| Command | Does |
|---|---|
| `tui` / no arguments | Open profiles, login management and all settings in a terminal menu |
| `init` | Interactive onboarding; writes `~/.config/silo/config.json` |
| `config [KEY [VALUE...]]` | Show all settings, read one, or set one (`--add` / `--drop` for lists, `--unset`, `--edit`) |
| `ls [-a]` | Profiles of the selected tool (`-a`: all tools) with login, account and background-daemon state |
| `new NAME [--login L] [--current]` | Create a profile using login `L` (default: `NAME`); `--current` imports this machine's current login as it |
| `rename NAME NEW_NAME` | Rename a profile, keeping history and its default account |
| `rm NAME [-y]` | Delete a profile, stopping its background agents and ssh broker first; its login is kept |
| `login [ls [-a]]` | Logins, their accounts and the profiles that default to them |
| `login add NAME [--current]` | Create an empty login (log in with `silo PROFILE --login NAME auth login`), or import the current one |
| `login use PROFILE LOGIN` | Make `LOGIN` the default login of `PROFILE` |
| `status [-a]` | Usage limits of every login: 5-hour, weekly and per-model windows, how much is used and when each resets |
| `login rm NAME [-y]` | Delete a login (refused while a profile defaults to it) |
| `claude\|codex\|omp [--profile NAME] [--login NAME] [ARGS...]` | Run an agent; omitted login uses the profile default |
| `NAME [--login L] [ARGS...]` | Run the tool as profile `NAME` (with login `L` for this run); every other flag passes through (`silo work -c`, `silo work --bg '...'`) |
| `NAME --shell` | A shell inside `NAME`'s sandbox, to see exactly what the agent sees |
| `check-update` / `update` | Check for / install a newer silo |
| `-t, --tool claude\|codex\|omp` | Choose the tool (default: claude; `silo-codex` and `silo-omp` default to theirs) |

## Configuration

`~/.config/silo/config.json`, written by `silo init` and `silo config`:

```console
$ silo config nice 5
✓ nice = 5
$ silo config writable --add ~/data
✓ writable = ~/code/tmp, ~/data
$ silo config memory_max --unset
$ silo config --edit              # or open the JSON in $EDITOR
```


```json
{
  "config_version": "1.2",
  "silo_min_version": "0.6.0",
  "writable": ["~/code/tmp"],
  "readable": ["~/datasets"],
  "path_dirs": true,
  "git_config": true,
  "gpg": true,
  "brokered": {"gh": ["pr", "issue", "run list", "run view", "repo view"]},
  "hidden": ["~/.config/gh", "~/.git-credentials", "~/.netrc", "~/.gnupg", "~/.aws"],
  "ssh_keys": ["id_ed25519", "id_work"],
  "ssh_config": true,
  "ssh_hosts": ["mycluster", "*.lab.example.org"],
  "nice": 10,
  "ionice": "idle",
  "memory_max": "8G",
  "swap_max": "0",
  "check_updates": "ask",
  "logins": {"claude/research": "main"}
}
```

| Key | Default | Meaning |
|---|---|---|
| `writable` | `[]` | Extra read-write paths (the cwd and the profile always are) |
| `readable` | `[]` | Extra read-only paths |
| `overlays` | `[]` | Paths (such as a toolchain's home) the agent sees with your files and may change; the changes are a throwaway copy that vanishes when the run ends (bwrap ≥ 0.8; older ones mount them read-only) |
| `path_dirs` | `true` | Expose the `PATH` directories under your home (your installed tools), read-only, plus what their links point to: a uv tool's venv and its python, a node package, the folder of a linked binary |
| `git_config` | `true` | Expose `~/.gitconfig` and `~/.config/git`, read-only |
| `gpg` | `false` | Sign/decrypt through your gpg-agent's restricted socket |
| `brokered` | `gh`: common subcommands | Commands run on the host, by allowed subcommand prefix |
| `hidden` | common secret paths | Masked even inside mapped paths, on top of every tool's login files |
| `ssh_keys` | `[]` | Keys in `~/.ssh` loaded into the profile's private ssh-agent; empty = no ssh |
| `ssh_config` | `false` | Let brokered ssh use your `~/.ssh/config` (identity lines stripped) |
| `ssh_hosts` | `[]` | Allowed ssh destinations, globs ok; empty = any host |
| `ask` | `true` | Ask (tuios popup, else `yad`) instead of refusing an ssh host, brokered subcommand or requested path outside the allowlist |
| `clipboard` | `true` | Let the agent read **images** from the host clipboard (pasting screenshots); never text |
| `nice` | `10` | CPU niceness, 0 (normal) to 19 (lowest) |
| `ionice` | `idle` | IO priority: `idle` \| `low` \| `normal` |
| `memory_max` | `""` | Memory cap, e.g. `8G` or `50%`; needs a systemd user session, skipped with a warning otherwise |
| `swap_max` | `""` | Swap cap alongside `memory_max`, e.g. `0` |
| `logins` | `{}` | `"tool/profile": login` for profiles not using the login of their own name (`silo login use`) |
| `check_updates` | `ask` | `ask` \| `always` \| `never` |

Environment overrides: `SILO_ROOT` (default `~/.config/silo`), `SILO_SSH_KEYS` (space- or comma-separated).
They apply to one run and are never written to the file.

**Versioned.** The file records `config_version` and `silo_min_version`, the
oldest silo that understands it. An older silo refuses a config that needs a
newer release (and says `silo update`), refuses a newer major config version,
and only warns on a newer minor one. Configs from before versioning load as-is
and are stamped on the next save.

## Brokered access: ssh, gpg, gh

### ssh

Inside the sandbox `~/.ssh` does not exist and `/usr/bin/ssh` is a
dozen-line shim. It hands its arguments and its stdin/stdout/stderr (the actual
file descriptors, so interactive terminals work) to a broker running on the
host, which:

1. **vets the arguments** — refuses `-F`, `-i`, `-E`, `-S`, `-G`, `-J`, `-v`,
   any `-o` outside a small safe list (so no `ProxyCommand` or `LocalCommand`),
   unix-socket forwards, and destinations outside `ssh_hosts`;
2. **runs the real ssh** with a per-profile `ssh-agent` holding only your
   chosen keys (dropping one from the config restarts the agent without it), and optionally your ssh config with every `IdentityFile`,
   `IdentityAgent` and `CertificateFile` line removed;
3. **ties lifetimes together** — if the agent's ssh is killed, the host ssh
   and anything it spawned are killed too.

`scp`, `rsync -e ssh` and `git` over ssh go through the same shim. The private
key never enters the sandbox; the agent can use it only against hosts you allow.

### gpg

With `gpg` on, the profile gets its own `GNUPGHOME` holding **public keys and
ownertrust only**, copied from your keyring on each run. Its agent socket is
your gpg-agent's `extra` socket, the restricted socket gpg provides for
forwarding: it can sign and decrypt, prompts with pinentry **on the host**, and
cannot export or change secret keys. Signed git commits work as usual.

### gh and other commands

`brokered` maps a command to allowed subcommand prefixes. The command's shim
sends its arguments, working directory and terminal to the host broker, which
runs the real `gh` with your login. A call is refused unless it matches a
prefix (`gh pr create` matches `pr`; `gh auth token` and `gh api` match
nothing by default) **and** the working directory is inside the sandbox's
writable paths. The token in `~/.config/gh` is hidden from the sandbox.

### Approvals, runtime grants and tuios

With `ask` on, a host outside `ssh_hosts`, a subcommand outside `brokered`, or
a path the agent asks for is not refused outright: silo asks **where the
sandbox was started**:

1. **tuios**: started from a [tuios](https://github.com/Gaurav-Gosain/tuios)
   pane, the question opens as a `tuios popup` in that session, so it works
   over ssh too (the popup runs `silo _prompt`; silo draws it, tuios hosts it).
   Keys reach it in typing mode; in window mode press `i` first.
2. **Desktop**: started with a display (a desktop terminal, or `ssh -X`), a
   `yad` popup on that display.
3. **Nowhere**: plain ssh or a tty: refused, with the command that allows it
   for good (`silo config --profile NAME ssh_hosts --add HOST`, ...).

Answers: **Deny**, **Allow once**, **This session** (until the broker
restarts) or **Always** (saved to the profile's settings). One question at a
time; no answer in 120 s denies. Every answer is logged to the run's
`broker.log`. Blocked ssh options, working directories outside the writable
paths and credential paths are refused without asking.

**Paths at runtime.** Inside the sandbox, `silo-request [--rw] PATH [REASON]`
asks for a host path; Claude also gets it as the `request_access` tool of a
`silo` MCP server. On yes the path is mounted into the *running* sandbox, at
the same place, read-only unless `--rw` (Linux ≥ 5.2; the agent cannot unmount
it). `~/.ssh`, logins, `hidden` paths, silo's own state, and anything
containing them are never granted.

**Desktop apps.** Inside the sandbox, `xdg-open FILE|URL` and
`silo-open APP [ARGS...]` start an app on your desktop (Wayland or X11): the
one the sandbox was started from, else the first one found. The app runs on
the host, outside the sandbox, so silo asks first: *Allow once*, *This
session*, or *Always* (adds the app to `gui_apps`). Shells, terminals,
interpreters, `sudo`-likes and launchers are never opened; file arguments must
be paths the sandbox can already see; URLs must be `http(s)` or `mailto`.
The sandbox itself never gets the display socket.

**omp (oh-my-pi).** A profile is omp's agent dir (`PI_CODING_AGENT_DIR`) and
gets its own copy of `~/.omp` (logs, run state, natives), with `AGENTS.md`,
`CLAUDE.md` and `skills` linked in. A login is an `agent.db` holding the
provider credentials; `--current` re-imports this machine's via `omp auth
export`/`import`. omp encrypts them with a key in the OS keyring, which the
sandbox cannot reach, so a silo login keeps them unencrypted (mode 0600, like
codex's `auth.json`). Each run copies `~/.omp/agent/.env` into the profile and
maps in, read-only, the files it and `models.yml` name (`apiKey: "!cat
~/keys/x.key"`, `NODE_EXTRA_CA_CERTS`), so self-hosted models work. Usage and plan columns are claude/codex only.

**Notifications.** Claude's `Notification` and `Stop` hooks call
`silo-notify`: in tuios the pane's agent state turns *blocked* or *done* (and
rings the bell); on a desktop, a notification when the agent waits for you.

**tuios windows.** `silo tuios [PROFILE]` opens the agent in a new tuios
window. The sandbox never sees `TUIOS_*` variables or the tuios socket (that
socket controls every pane), so the agent cannot answer its own popups.

### Clipboard images

The sandbox cannot reach your display, so `wl-paste` and `xclip` inside it are
shims to the broker. It runs them on the host only to list the clipboard's
types or read an `image/*` type, so pasting a screenshot works while text,
writing and the primary selection stay out of reach. Turn `clipboard` off to
drop the shims.

Git over **https** has no broker: use ssh remotes (brokered above) or `gh`.

### notify-email

To run the notification helper with the host's mail configuration, add
`"notify-email": ["*"]` to `brokered` in settings, keeping existing entries.
`*` allows all arguments for a command without subcommands. Restart the silo
session to mount its shim. Mail credentials stay on the host; stdin, exit status,
and Claude/Codex session IDs pass through the broker for message threading.

Attachments must be regular files inside the sandbox's writable paths, including
when reached through symlinks. Use full option names (`--attach`, not `--att`).
Copy sandbox-only `/tmp` attachments into the project before sending.
Use `notify-email --dry-run "Subject" "Body"` to check without sending mail.

## How it works

```
 host                                           sandbox (bwrap, per run)
┌───────────────────────────────┐            ┌──────────────────────────────────┐
│ silo NAME ...                 │   exec     │ claude / codex                   │
│  · reads config.json          │ ─────────► │  CLAUDE_CONFIG_DIR / CODEX_HOME  │
│  · starts broker + ssh-agent  │            │   = ~/.config/silo/<tool>/NAME   │
│                               │            │                                  │
│ ssh broker (per profile)      │ ◄───────── │ /usr/bin/ssh  = shim             │
│  · vets argv, runs real ssh   │  unix sock │ ~/.ssh        = empty            │
│  · ssh-agent: chosen keys only│  + fds     │ /             = read-only        │
│  · gh with your token         │            │ ~             = empty tmpfs      │
│ $XDG_RUNTIME_DIR (hidden)     │            │ cwd, profile, writable = rw      │
│ host ssh-agent, dbus (hidden) │            │ /tmp = NAME/tmp (persistent)     │
└───────────────────────────────┘            └──────────────────────────────────┘
```

**Profiles.** `~/.config/silo/<tool>/<name>/` is the tool's whole config
directory, minus the login. A new profile copies your settings (`settings.json`,
`config.toml`) and symlinks shared instructions (`CLAUDE.md`, `AGENTS.md`,
skills), so edits to those apply everywhere.

**Logins.** `~/.config/silo/logins/<tool>/<name>/` holds one account: the
credential file (`.credentials.json`, `auth.json`) and, for claude, the
`oauthAccount` record from `.claude.json`. A profile defaults to the login of
its own name; `silo login use` changes that (stored as `logins` in
`config.json`) and `--login` overrides it for one run. The login is chosen
**per sandbox**: silo binds only that login's directory into the run and points
the tool at it — claude through `CLAUDE_SECURESTORAGE_CONFIG_DIR`, which
relocates just its credentials (claude refuses symlinked credentials and
replaces the file by rename, so neither a link nor a file bind would do); codex
through a symlink from the profile's `auth.json`. So one profile can run under
several logins at once, and the other logins stay hidden. silo also writes the
login's account record into the profile's `.claude.json`, saving the previous
one back to its login. Profiles from silo < 0.6 migrate the same way on
their first run: their credentials become the login of the same name.

**Mount layout.** `/` is bound read-only; `/tmp` is the profile's own
persistent directory; `$XDG_RUNTIME_DIR` is replaced by an empty tmpfs (it
holds the host ssh-agent, the session bus and editor/terminal servers — all
ways out); your home is replaced by an empty tmpfs. Mapped back read-only: your
`readable` paths, the `PATH` directories under your home and the packages
their links point to, git config, the
tool's own binary and claude's shared instructions. Mapped back read-write: the
working directory, the profile and your `writable` paths. Your `overlays`
are mounted copy-on-write, so the host copy never changes. Finally every login
file and `hidden` path inside anything mapped back is masked. Writes elsewhere
in home land in the tmpfs and vanish when the run ends.

**Resource limits.** `silo` execs `systemd-run --user --scope` (when a memory
limit is set), then `nice` and `ionice`, then `bwrap`. Limits are inherited, so
background agents and every tool the agent runs share the same cap.

**Background agents and Remote Control.** Claude Code's background daemon
listens on a socket under `/tmp`. Because each profile's `/tmp` persists,
`silo work --bg 'task'` keeps running after you exit, and the next
`silo work agents` finds it. Remote Control works unchanged. `silo ls` shows
which profiles have a daemon running.

```bash
silo work agents                    # list background sessions (attach, logs, stop by id)
silo work stop ID                   # stop one session
silo work daemon stop --any         # stop the daemon and all its sessions
silo work daemon stop --any --keep-workers   # stop the daemon, leave sessions running
```

The daemon is started on demand ("transient"), which is why `daemon stop`
needs `--any`. Run these from a project directory like any other silo command.

**The ssh broker** (and the profile's ssh-agent) also run per profile, started
on demand and idle otherwise. `silo rm NAME` stops them; to stop them earlier:

```bash
kill $(cat /run/user/$UID/silo/claude-NAME/broker.pid /run/user/$UID/silo/claude-NAME/agent.pid)
```

They start again on the profile's next run.

**Talking between sessions.** Claude Code discovers peers through a session
registry and sockets, and ignores peers in another PID namespace. silo shares
the registry (`~/.claude/sessions`) and socket directory across all profiles
and keeps the host PID namespace, so sessions of different accounts — and
your unsandboxed claude — can list and message each other.

**Adding a tool.** A tool is one `Tool(...)` entry: binary, the environment
variable that relocates its config, files to copy or link into new profiles,
its login files, and how to read the account email.

## Limitations

- Linux only (bubblewrap); unprivileged user namespaces must be enabled.
- One claude profile can run under several logins at once, but its
  `.claude.json` holds a single account record (email, organization), which
  follows the latest launch; credentials are unaffected. Codex profiles share
  one `auth.json` link, so concurrent codex runs of a profile use the latest
  launch's login.
- The network namespace is shared (agents need the network), so abstract
  unix sockets such as X11's remain reachable.
- Window resizes are not forwarded to brokered interactive ssh sessions.
- Everything under a mapped-back path is visible, so check what your
  `readable`/`writable`/`overlays` paths, the PATH directories under your home
  and the packages their links point to contain.
- Git over https has no credential broker; use ssh remotes or `gh`.
- `--shell` must be the only argument after the profile name.

## License

[MIT](LICENSE)
