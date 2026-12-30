#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""EXPERIMENTAL example: hides secret values in what a coding agent's tools print. Names stay, values become [secret-hidden].

One program for three Claude Code hook events:
  PostToolUse         replaces known secret values, and things shaped like secrets, in the output
  PostToolUseFailure  can't change the output, so it warns when a value got through
  PreToolUse          refuses to write [secret-hidden] into a file; refuses commands that exist
                      to print a stored token
"Known" values are read from files with secret-like names in the project, in folders and files the
command names, and in files that the output itself names. It changes no command and writes no file.
Values are never logged or printed. When it can't finish its work, it withholds the output.
README.md lists what it misses.
"""
import base64, fnmatch, glob, itertools, json, os, re, signal, stat, sys, time, urllib.parse

MARK = "[secret-hidden]"  # must not be something that occurs in ordinary code
SECONDS = 8  # give the hook a longer timeout than this, so that it can still withhold the output
SKIP_KEYS = {"type", "mode", "base64"}  # parts of a tool result that aren't text
LABELS = SKIP_KEYS | {"status", "filePath", "filename"}  # left as they are when output is withheld, so that its shape stays valid
COMMON = {"password", "postgres", "postgresql", "changeme", "username", "localhost", "required", "disabled", "development", "production"}  # hidden only beside their name
INCOMPLETE = []
NAMES = [".env", ".env.*", "*.env", "env.sh", ".envrc", ".netrc", ".pgpass", ".npmrc", ".pypirc", ".git-credentials", "*.key", "*.pem",
         "*.p8", "*.tfvars", "*.token", "id_rsa", "id_ed25519", "id_ecdsa", "client_secret*.json", "credentials", "auth.txt",
         "database.yml", "docker-compose*.yml", "compose*.y*ml", "appsettings*.json", "local.settings.json"]
WORDY = re.compile(r"secret|credential|passw|vault", re.I)
WORDY_EXT = {"", ".env", ".json", ".txt", ".yml", ".yaml", ".sh", ".conf", ".ini", ".toml", ".cfg", ".properties"}
HARMLESS = re.compile(r"\.(pub|example|sample|template|dist|md|py|js|ts)$|(^|[/_.-])(ca|cert|chain|fullchain|cacert)(?![^/]*key)[^/]*\.pem$|(^|/)(locales?|i18n|lang|translations)/([^/]+/)?passwords?\.json$|^/etc/(ssl/|passwd$)", re.I)
SECRET_KEY = re.compile(r"pass|pwd|secret|token|api_?key|private|credential|(^|[_.-])(auth|pw)($|[_.-])|dsn|salt|webhook|signing|encrypt|mnemonic|(master|access|account|session)_?key|(^|[_.-])key$|connection", re.I)
SETTING = re.compile(r"(provider|name|path|file|dir|host|port|mode|type|ttl|enabled|length|limit|(?<![a-z])count|expiry|image|model|brokers?|version|region|bucket|max_tokens)['\"]?\s*[=:]?\s*['\"]?$", re.I)  # names whose values aren't secret
PRUNE = {"node_modules", ".git", ".venv", "venv", "site-packages", "__pycache__", ".cache", "dist", "build", "target"}
# Every repetition below is bounded, or can start only once per run of characters: long output must not stall the agent.
SHAPES = [re.compile(p, re.S) for p in (
    r"(?P<keep>(?<![a-z0-9+.\-])[a-z][a-z0-9+.\-]{0,30}://[^\s:/@'\"]{0,200}:)(?P<v>[^\s@/'\"]{3,500})(?=@)",
    r"(?P<keep>(?<![A-Z0-9_])[A-Z0-9_]{0,60}(?:PASS|PASSWORD|PWD|SECRET|TOKEN|API_?KEY|PRIVATE_KEY|CREDENTIALS?)[A-Z0-9_]{0,60}=['\"]?)(?P<v>[^\s'\"$<\[(]{6,})",
    r"(?P<keep>)(?P<v>(?<![\w\-])(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{40,}|glpat-[\w\-]{20,}|sk-[\w\-]{24,}|xox[abprs]-[\w\-]{20,}|AKIA[0-9A-Z]{16}|AIza[\w\-]{35}|[sr]k_live_[A-Za-z0-9]{16,}|npm_[A-Za-z0-9]{30,}|hf_[A-Za-z0-9]{30,}|eyJ[\w\-]{10,}\.[\w\-]{10,}\.[\w\-]{10,})\b)",
    r"(?P<keep>https://hooks\.slack\.com/services/)(?P<v>[\w/]{10,})",
    r"(?P<keep>\$\{[A-Z0-9_]{0,60}(?:PASS|PWD|SECRET|TOKEN|API_?KEY|CREDENTIAL)[A-Z0-9_]{0,60}:?[-=])(?P<v>[^}\s'\"$]{6,})",
    r"(?P<keep>-----BEGIN [A-Z ]{0,40}PRIVATE KEY(?: BLOCK)?-----)(?P<v>(?:\\[nr]|[A-Za-z0-9+/=]){16,})")]  # a key on one line; see key_lines() for the rest
PATH_HINT = re.compile(r"env|secret|cred|passw|vault|key|pem|p8|token|tfvars|netrc|pgpass|rc$|ya?ml|json|auth\.txt|id_", re.I)
TOKEN_PRINTERS = re.compile(r"(?:^|[;&|(\n])\s*(?:gh\s+auth\s+token\b|gcloud\s+[\w\s-]*print-(access|identity)-token\b|security\s+find-\S+-password\b[^|;&]*\s-\w*w|aws\s+configure\s+export-credentials\b)")


class OutOfTime(BaseException):
    """Not an Exception, so that no handler for a bad file can swallow it."""


def stop(*_): raise OutOfTime()


def is_secret(path):
    b = os.path.basename(path.rstrip("/"))
    if not b or HARMLESS.search(path): return False
    ext = os.path.splitext(b)[1].lower()
    return any(fnmatch.fnmatch(b, n) for n in NAMES) or (bool(WORDY.search(b)) and ext in WORDY_EXT) or \
        (any(d in (".secrets", "secrets") for d in path.split("/")[:-1]) and ext in WORDY_EXT)


def walk(root, limit=1.5):
    t0, found = time.time(), []
    for d, ds, fs in os.walk(root):
        ds[:] = [x for x in ds if x not in PRUNE]
        found += [os.path.join(d, f) for f in fs if is_secret(os.path.join(d, f))]
        if time.time() - t0 > limit or len(found) > 300: INCOMPLETE.append(root); break
    return found


def random_looking(v):
    return len(v) >= 16 and not re.search(r"\s", v) and bool(re.search(r"\d", v)) and bool(re.search(r"[A-Za-z]", v)) \
        and not re.match(r"(https?|file)://|[./~]|v?\d+\.\d+", v) and len(set(v)) >= 8


def text_of(path):
    """The text of a regular file of sensible size, else None. Named pipes, devices and folders are never opened."""
    try:
        st = os.stat(path)
        if not stat.S_ISREG(st.st_mode): return None
        if st.st_size > 1_000_000: INCOMPLETE.append(path); return None
        with open(path, encoding="utf-8-sig", errors="replace") as f: t = f.read()
    except OSError: return None
    return None if "\x00" in t else t


def values(path):
    """Secret values in one file. If the file can't be understood, every longer line in it counts as one."""
    text = text_of(path)
    if text is None: return set(), set()
    try: return parse(path, text)
    except Exception: return {s.strip() for s in text.splitlines() if len(s.strip()) >= 8}, set()


def parse(path, text):
    """Long values, to hide anywhere, and (name, value) pairs of short or common ones, to hide only beside their name."""
    long_, short = set(), set()
    keyfile = "PRIVATE KEY" in text or path.endswith((".key", ".p8"))

    def add(v, key="", literal=False):
        v = re.sub(r"^[&!]\S+\s+", "", v.strip()).strip("'\"")
        m = re.fullmatch(r"\$\{\w+:?[-=](.+)\}", v)  # the default in ${NAME:-default}
        if m: add(m.group(1), key); return
        m = re.search(r"://[^\s:/@]*:(?!\d+/)([^\s@]+)@", v)
        if m: add(m.group(1), "password"); return
        m = re.search(r"://([^\s:/@]{12,})@", v)
        if m: add(m.group(1), "token"); return
        if re.fullmatch(r"<.*>|true|false|null|none|yes|no|", v, re.I) or not literal and re.fullmatch(r"\$\{?\w+\}?", v): return
        if SETTING.search(key) or re.fullmatch(r"-----(BEGIN|END) [A-Z ]+-----", v): return
        if SECRET_KEY.search(key) or random_looking(v): (short.add((key, v)) if len(v) < 8 or v.lower() in COMMON else long_.add(v))

    def tree(x, key=""):
        if isinstance(x, dict):
            for k, y in x.items():
                if random_looking(str(k)): long_.add(str(k))
                tree(y, str(k))
        elif isinstance(x, list): [tree(y, key) for y in x]
        elif isinstance(x, (str, int)) and not isinstance(x, bool): add(str(x), key)
    try: tree(json.loads(text))
    except (ValueError, RecursionError): pass
    if path.endswith("netrc"): [add(x, "password ") for x in re.findall(r"\bpassword\s+(\S+)", text)]
    for k, v in re.findall(r"\$\{(\w+):?[-=]([^}]+)\}", text): add(v, k)
    key, until, indent = "", None, 0  # until: what ends a value that runs over several lines
    for line in text.splitlines():
        s = line.strip(); deep = len(line) - len(line.lstrip())
        if until is not None and s:
            if until == "indent" and deep <= indent: until = None
            else:
                part = s.split(until)[0].strip() if until != "indent" else s
                if SECRET_KEY.search(key) and not SETTING.search(key) and len(part) >= 8 and "-----" not in part: long_.add(part.rstrip("\\"))
                m = re.match(r"['\"]?([\w.\-]+)['\"]?\s*[=:]\s*['\"]?([^'\"]+)", s)  # a setting inside the value, as in JSON
                if m: add(m.group(2).rstrip(", "), m.group(1))
                if until != "indent" and until in s: until = None
                continue
        m = re.match(r"(?:[#;]\s*)?(?:-\s+)?(?:export\s+|set\s+)?['\"]?([\w.\-/:@]+?)['\"]?\s*(?:=|:\s)\s*(.*?),?$", s)
        if m:
            key = m.group(1); v = m.group(2); indent = deep
            q = v[:3] if v[:3] in ('"""', "'''") else v[:1] if v[:1] in ("'", '"') else "-----END" if "-----BEGIN" in v and "-----END" not in v else ""
            until = "indent" if re.fullmatch(r"[|>][+-]?\d*(\s*#.*)?", v) else q if q and q not in v[len(q):] else None
            literal = v[:1] == "'"
            if v[:1] in ("'", '"') and v.find(v[0], 1) > 0: v = v[1:v.find(v[0], 1)]
            else: v = re.split(r"\s+#", v)[0]
            if not SECRET_KEY.search(key) or SETTING.search(key): until = None  # its next lines may hold settings of their own
            add(v, key, literal)
        if re.fullmatch(r"[A-Za-z0-9+/_.\-]{16,}={0,2}", s) or (len(text.split()) == 1 and len(s) >= 8): long_ |= {s, s.rstrip("=")}  # a bare secret
        if path.endswith((".pgpass", ".git-credentials")) and ":" in s: add(re.split(r"[:@]", s)[-1 if "pgpass" in path else -2], "password")
        if m and SETTING.search(key) or re.fullmatch(r"(-\s+)?[\w.\-]+:", s): continue  # a harmless setting, or only a name
        if m and "-----BEGIN" in m.group(2): long_ |= {w for w in re.split(r"\\n|[\s'\"]+", m.group(2)) if len(w) >= 16 and "-----" not in w}  # a key on one line
        for w in re.split(r"[\s'\",;=:@()\[\]{}<>]+", m.group(2) if m else s):
            if random_looking(w) or (keyfile and not m and len(w) >= 16 and "-----" not in w): long_.add(w)
    return {v for v in long_ if len(v) >= 8}, short


def project_root(cwd):
    p, home = cwd, os.path.expanduser("~")
    while p not in ("/", home, os.path.dirname(p)):
        if os.path.exists(os.path.join(p, ".git")): return p
        p = os.path.dirname(p)
    return cwd


def sources(d, texts):
    """Files whose values may show up in this output."""
    cwd = d.get("cwd") or os.getcwd(); inp = d.get("tool_input"); inp = inp if isinstance(inp, dict) else {"command": inp}
    root, start = project_root(cwd), os.path.realpath(os.environ.get("CLAUDE_PROJECT_DIR") or cwd)
    if (os.path.realpath(root) + "/").startswith(start.rstrip("/") + "/"): root = start  # the wider of the two
    files = set(walk(root))
    if start != root and not (start + "/").startswith(os.path.realpath(root).rstrip("/") + "/"): files |= set(walk(start))  # working in another folder
    words = [str(inp.get(k) or "") for k in ("file_path", "path", "notebook_path")] + re.split(r"[\s'\"=;|&()<>]+", str(inp.get("command") or ""))
    named = {w for t in texts for w in re.findall(r"[\w./~@+\-]+", t) if len(w) <= 400 and PATH_HINT.search(os.path.basename(w))}
    seen = 0
    for w in list(dict.fromkeys(words)) + sorted(named)[:5000]:
        if not w or len(w) > 400: continue
        p = os.path.normpath(os.path.join(cwd, os.path.expanduser(w.replace("$HOME", "~"))))
        if w not in named and re.search(r"[*?\[]", w): files |= {f for f in itertools.islice(glob.iglob(p), 200) if is_secret(f) and os.path.isfile(f)}
        elif is_secret(p) and os.path.isfile(p): files.add(p)
        elif w not in named and "/" in w and seen < 4 and p != root and not root.startswith(p.rstrip("/") + "/") and os.path.isdir(p): seen += 1; files |= set(walk(p, 0.7))
    return files


def key_lines(t):
    """Hides the lines of private keys, also behind a prefix such as "file:12:". A mere mention of a key's header hides nothing."""
    if "-----BEGIN" not in t: return t
    lines, left = t.split("\n"), 0  # left: how many lines without key text may still come before the key counts as over
    for n, line in enumerate(lines):
        if re.search(r"-----BEGIN [A-Z ]{0,40}PRIVATE KEY(?: BLOCK)?-----", line): left = 6
        elif "-----END" in line: left = 0
        elif left:
            last = n + 1 < len(lines) and "-----END" in lines[n + 1]
            m = re.search(r"[A-Za-z0-9+/=]+\s*$", line[-2000:])
            if m and (last or len(m.group().strip()) >= 30): lines[n] = line[:len(line) - len(m.group())] + MARK; left = 6
            else: left -= 1
    return "\n".join(lines)


def hider(files, old=()):
    long_, short = set(), set()
    for path, text in old:  # what a file held before an edit
        a, b = parse(path, text); long_ |= a; short |= b
    for f in files:
        a, b = values(f); long_ |= a; short |= b
    if len(long_) > 20_000: INCOMPLETE.append("too many values"); long_ = set(sorted(long_, key=len, reverse=True)[:20_000])
    long_ |= {u for u in (urllib.parse.unquote(v) for v in long_ if "%" in v) if len(u) >= 8}
    forms = set()
    for v in long_:
        forms |= {v, json.dumps(v)[1:-1], urllib.parse.quote(v, safe="", errors="replace"), base64.b64encode(v.encode(errors="replace")).decode()}
    rx = re.compile("|".join(re.escape(v) for v in sorted(forms, key=len, reverse=True))) if forms else None
    near = [re.compile(r"(" + re.escape(k.strip()) + (r"\s+)" if k.endswith(" ") else r"['\"]?\s*[=:]\s*['\"]?)") + re.escape(v) + r"(?![\w])") for k, v in short if v]

    def hide(t):
        t = key_lines(t)
        if rx: t = rx.sub(MARK, t)
        for r in near: t = r.sub(lambda m: m.group(1) + MARK, t)
        for r in SHAPES: t = r.sub(lambda m: m.group(0) if MARK in m.group("v") or m.group("keep")[-1:] in "='\"" and SETTING.search(m.group("keep")) else m.group("keep") + MARK, t)
        return t
    return hide


def strings(x):
    if isinstance(x, str): yield x
    elif isinstance(x, dict):
        for k, v in x.items():
            if k not in SKIP_KEYS: yield from strings(v)
    elif isinstance(x, list):
        for v in x: yield from strings(v)


def each(x, f, skip=SKIP_KEYS):
    if isinstance(x, str): return f(x)
    if isinstance(x, dict): return {k: v if k in skip else each(v, f, skip) for k, v in x.items()}
    if isinstance(x, list): return [each(v, f, skip) for v in x]
    return x


def answer(event, message="", **k):
    print(json.dumps({**({"systemMessage": "Secret mask: " + message} if message else {}), "hookSpecificOutput": {"hookEventName": event, **k}}), flush=True)


def after(d):
    r = d.get("tool_response"); note = ""
    try:
        path = str((d.get("tool_input") or {}).get("file_path") or "") if isinstance(d.get("tool_input"), dict) else ""
        old = [(path, r[k]) for k in ("originalFile", "oldString") if isinstance(r, dict) and isinstance(r.get(k), str)] if is_secret(path) else []
        new = each(r, hider(sources(d, list(strings(r))), old))
        if INCOMPLETE: note = "not every secrets file could be read, so some values may be shown."
    except (Exception, OutOfTime) as e:  # when masking fails, show nothing
        note = f"it failed with {type(e).__name__}, so the output was withheld."
        new = each(r, lambda t: t and f"[output withheld: the secret mask failed with {type(e).__name__}]", LABELS)
    if new != r: answer("PostToolUse", note, updatedToolOutput=new, additionalContext=f"A hook replaced secret values in this output with {MARK}. The files hold the real values. Do not write {MARK} into a file.")
    elif note: answer("PostToolUse", note)


def failed(d):
    t = str(d.get("error") or "") + "".join(strings(d.get("tool_response")))
    if hider(sources(d, [t]))(t) != t:
        answer("PostToolUseFailure", "a failed command printed a secret value into this session's transcript. Consider replacing that secret.",
               additionalContext="The output above holds a secret value. Do not repeat it, and tell the user that it was printed.")


def before(d):
    tool, i = d.get("tool_name"), d.get("tool_input")
    i = i if isinstance(i, dict) else {"command": i}
    def deny(why): answer("PreToolUse", permissionDecision="deny", permissionDecisionReason="Secret mask: " + why)
    if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        edits = [i] + [e for e in i.get("edits") or [] if isinstance(e, dict)]
        if any(str(e.get(k) or "").count(MARK) > str(e.get("old_string") or "").count(MARK) for e in edits for k in ("content", "new_string", "new_source")):
            deny(f"{MARK} stands for text you were not shown. Written into a file, it would sooner or later replace the real text. Edit only the lines you need, or ask the user to make the change.")
        return
    c = str(i.get("command") or "")
    if TOKEN_PRINTERS.search(c) and not re.search(r"\$\([^)]*(gh\s+auth|gcloud|security\s+find|aws\s+configure)|\|\s*(pbcopy|wc|shasum|sha256sum|docker\s+login|gh\s+auth\s+login)|>\s*/dev/null", c):
        return deny("this command prints a stored token. Use it inside $(...) where it is needed, or ask the user to run it.")
    if MARK.strip("[]") in c and not re.fullmatch(r"\s*(grep|rg|git\s+grep)\s[^>;&|`$\n]*(\|\s*(head|tail|wc|sort|uniq|cut)\b[^>;&|`$\n]*)*", c):  # searching for the mark is fine
        deny(f"{MARK} stands for text you were not shown, and this command may write it over the real text.")


if __name__ == "__main__":
    if hasattr(signal, "SIGALRM"): signal.signal(signal.SIGALRM, stop); signal.alarm(SECONDS)
    try:
        d = json.load(sys.stdin)
        {"PostToolUse": after, "PostToolUseFailure": failed, "PreToolUse": before}[d["hook_event_name"]](d)
    except (Exception, OutOfTime) as e:  # exit code 2 makes the agent stop a call that hasn't run yet, and report the problem after one that has
        print(f"Secret mask: failed with {type(e).__name__}. The output, if any, was not checked for secrets.", file=sys.stderr); sys.exit(2)
