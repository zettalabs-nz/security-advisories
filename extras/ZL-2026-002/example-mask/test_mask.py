"""Tests for secret-mask.py with made-up secrets in a temporary folder. Run: python3 test_mask.py"""
import base64,json,os,subprocess,sys,tempfile,time
HERE=os.path.dirname(os.path.abspath(__file__)); H=os.path.join(HERE,"secret-mask.py"); T=tempfile.TemporaryDirectory(); R=os.path.realpath(T.name); bad=n=0
def w(p,t): p=os.path.join(R,p); os.makedirs(os.path.dirname(p),exist_ok=True); open(p,"w").write(t); return p
def hook(ev,tool,inp,out=None,cwd="app",**k):
    d={"hook_event_name":ev,"tool_name":tool,"tool_input":inp,"cwd":os.path.join(R,cwd),**k}
    if out is not None: d["tool_response"]=out
    r=subprocess.run([sys.executable,"-I","-S",H],input=json.dumps(d),capture_output=True,text=True,timeout=30)
    if r.returncode or r.stderr: print("CRASH",r.stderr[-300:])
    return json.loads(r.stdout) if r.stdout.strip() else {}
def bash(text,cmd="x",cwd="app"):
    o=hook("PostToolUse","Bash",{"command":cmd},{"stdout":text,"stderr":"","interrupted":False},cwd); return o.get("hookSpecificOutput",{}).get("updatedToolOutput",{}).get("stdout",text)
def ok(c,what):
    global bad,n; n+=1
    if not c: bad+=1; print("WRONG:",what)
A="Zq8mK2vR7tLp4XwN"; B="hunter-two-fake"; C="fOheOQBaJVeWlYxDjbdQSw=="; K="MIIEvQIBADANBgkqhkiG9w0BAQEFAASC"; K2="ZmFrZXRhaWxmYWtldGFpbA=="; S="s3cr"
env=f"export NODE_ENV='development'\nPORT=7421\nexport CATALOG_DB_URL='postgres://lib:{A}@10.20.0.5:7421/catalog'\nADMIN_PASSWORD=\"{B}\" # note\nPIN_TOKEN={S}\nDEBUG=true\nREGION=ap-southeast-2\nLOG_FILE=/var/log/app/catalog.log\n"
F={"app/dev/env.sh":env,"app/.vault_pass":C+"\n","app/.env":f"RSA_PRIVATE_KEY=-----BEGIN PRIVATE KEY-----\n{K}\n{K2}\n-----END PRIVATE KEY-----\nJ=1\n","app/config/secrets.toml":f'password = """\nfakePass8 rest-of-it\n"""\n',
"app/config/secrets.yaml":f"db:\n  password: yamlFake99\n  host: db.internal\n  key: |\n    {K}\n","app/config/database.yml":"production:\n  password: railsFake77\n  adapter: postgresql\n","app/credentials.json":'{"client":{"id":"library-app","client_secret":"jsonFake55x","tokens":{"fakeTok1ENabc99zzQ":"ci"}}}',
"app/src/a.py":"PASSWORD_MIN_LENGTH = 12\ndef token(): return get_token()\n","other/.env":"OTHER_SECRET=elsewhereFake33\n","app/.netrc":"machine h login a password netrcFake11\n"}
P={k:w(k,v) for k,v in F.items()}
for f in ("app/dev/env.sh","app/.env","app/.vault_pass","app/config/secrets.toml","app/config/secrets.yaml","app/config/database.yml","app/credentials.json","app/.netrc"):
    o=bash(F[f]); 
    for v in (A,B,C,K,K2,"fakePass8 rest-of-it","yamlFake99","railsFake77","jsonFake55x","fakeTok1ENabc99zzQ","netrcFake11","="+S): ok(v not in o,f"{v[:6]}... shown from {f}")
o=bash(F["app/dev/env.sh"])
for v in ("NODE_ENV='development'","PORT=7421","CATALOG_DB_URL","lib:[secret-hidden]@10.20.0.5:7421/catalog","ADMIN_PASSWORD","PIN_TOKEN=[secret-hidden]","DEBUG=true","ap-southeast-2","/var/log/app/catalog.log"): ok(v in o,"should stay visible: "+v)
for c,t in {"rg":f"dev/env.sh:3:export CATALOG_DB_URL='postgres://lib:{A}@h/x'","json":json.dumps({"u":A,"p":B}),"base64":base64.b64encode(A.encode()).decode(),"echo":f"value is {A}","trace":f"connect failed for {B}@db","curl":f"> Authorization: Bearer {A}"}.items(): 
    o=bash(t); ok(A not in o and B not in o and base64.b64encode(A.encode()).decode() not in o,"form: "+c)
ok("elsewhereFake33" not in bash("OTHER_SECRET=elsewhereFake33","x"),"env-shaped value from an unknown file")
ok("elsewhereFake33" not in bash("it is elsewhereFake33",f"cat {R}/other/.env"),"file named in the command, outside the project")
ok("elsewhereFake33" not in bash(f"{R}/other/.env:1:x elsewhereFake33","grep -r x"),"file named in the output")
ok("elsewhereFake33" not in bash("v elsewhereFake33",f"grep -rn v {R}/other"),"folder named in the command")
for t in ("https://u:remoteFake1@h/x","GITHUB_TOKEN=ghp_"+"a1B2"*9,"key AKIAABCDEFGHIJKLMNOP","-----BEGIN RSA PRIVATE KEY-----\nabcd\n-----END RSA PRIVATE KEY-----","DB_PASSWORD='remoteFake2x'"): ok("[secret-hidden]" in bash(t,"ssh h x"),"shape: "+t[:22])
for t in (F["app/src/a.py"],"token: string; password?: string","commit 1ffb9ab3c0d2e4f5a6b7c8d9e0f1a2b3c4d5e6f7","sha256 "+"ab12"*16,"http://localhost:8080/a?b=c","git@github.com:o/r.git","ssh://git@code.x:22/a","PASSWORD=$OTHER","API_KEY=<your key>","3.12.4 library-app db.internal development","if [ -z \"$DB_PASSWORD\" ]; then","2026-12-29T10:00:00Z ok"): ok(bash(t)==t,"should be untouched: "+t[:40])
r={"type":"text","file":{"filePath":P["app/dev/env.sh"],"content":F["app/dev/env.sh"],"numLines":8}}; o=hook("PostToolUse","Read",{"file_path":P["app/dev/env.sh"]},r)["hookSpecificOutput"]["updatedToolOutput"]
ok(A not in json.dumps(o) and o["file"]["numLines"]==8 and o["file"]["filePath"]==P["app/dev/env.sh"],"file reader keeps its shape")
e={"filePath":P["app/dev/env.sh"],"oldString":"development","newString":"production","originalFile":env,"structuredPatch":[{"lines":[" "+x for x in env.split("\n")]}]}; ok(A not in json.dumps(hook("PostToolUse","Edit",{"file_path":P["app/dev/env.sh"]},e)),"edit result holds the original file")
deny=lambda t,i: hook("PreToolUse",t,i).get("hookSpecificOutput",{}).get("permissionDecision")=="deny"
ok(deny("Write",{"file_path":P["app/dev/env.sh"],"content":"A=[secret-hidden]"}),"write-back"); ok(deny("Edit",{"file_path":P["app/.env"],"old_string":"J=1","new_string":"J=[secret-hidden]"}),"edit write-back"); ok(deny("Bash",{"command":"echo 'A=[secret-hidden]' > .env"}),"shell write-back"); ok(deny("Write",{"file_path":R+"/app/new.txt","content":"API_PASSWORD=[secret-hidden]"}),"mark into a new file, which could then be moved over the real one")
ok(deny("Bash",{"command":"gh auth token"}),"token printer"); ok(not deny("Bash",{"command":"T=$(gcloud auth print-access-token); curl -H x"}),"token used in place")
ok("systemMessage" in hook("PostToolUseFailure","Bash",{"command":"x"},error=f"Exit code 1\n{A}"),"warns when a failure leaked"); ok(hook("PostToolUseFailure","Bash",{"command":"x"},error="Exit code 1")=={},"quiet otherwise")
# Changes nothing: no command is rewritten, no file is written
for c in ("cat dev/env.sh nofile","set -e; false; echo DEPLOYED","cd src","make"): ok(hook("PreToolUse","Bash",{"command":c})=={},"command left alone: "+c)
def state(): return {os.path.join(d,f):(os.stat(os.path.join(d,f)).st_mtime_ns,open(os.path.join(d,f),"rb").read()) for d,_,fs in os.walk(R) for f in fs}
kept=w("app/tool-results/b.txt",env*3); os.symlink(P["app/dev/env.sh"],R+"/app/tool-results/l"); s0=state(); bash(f"Output saved to {kept} and {R}/app/tool-results/l"); ok(state()==s0,"files named in the output are left alone")

# The mark is never written over real text
src=w("app/src/db.ts","import x from 'postgres'\n"); dep=w("app/deploy.sh","API_TOKEN=abc\nrun\n"); doc=w("app/notes.md","it prints [secret-hidden]\n")
ok(deny("Write",{"file_path":src,"content":"import x from '[secret-hidden]'"}),"mark into source code"); ok(deny("Edit",{"file_path":dep,"old_string":"run","new_string":"[secret-hidden]"}),"mark into a script")
ok(deny("MultiEdit",{"file_path":dep,"edits":[{"old_string":"run","new_string":"[secret-hidden]"}]}),"mark through several edits"); ok(deny("NotebookEdit",{"notebook_path":dep,"new_source":"[secret-hidden]"}),"mark into a notebook")
ok(deny("Write",{"file_path":"deploy.sh","content":"[secret-hidden]"}),"relative path"); ok(deny("Bash",{"command":"sed -i '' 's/abc/[secret-hidden]/' deploy.sh"}),"sed in place")
ok(not deny("Edit",{"file_path":doc,"old_string":"it prints [secret-hidden]","new_string":"it shows [secret-hidden]"}),"edit that keeps a mark already there")
ok(deny("Bash",{"command":"cd src && sed -i '' 's/abc/[secret-hidden]/' db.ts"}),"sed after cd"); ok(deny("Bash",{"command":"cat > x <<E\nA=[secret-hidden]\nE"}),"heredoc"); ok(not deny("Write",{"file_path":R+"/app/a.css","content":"[hidden] { display: none }"}),"ordinary web code"); ok(not deny("Edit",{"file_path":dep,"old_string":"run","new_string":"go"}),"ordinary edit")
ok(not deny("Bash",{"command":"grep -F '[secret-hidden]' deploy.sh"}),"searching for the mark")

# Common words are hidden only beside their name; the project root is searched too
w("app/docker-compose.yml","services:\n  db:\n    environment:\n      POSTGRES_PASSWORD: postgres\n"); o=bash("import postgres from 'postgres'\nPOSTGRES_PASSWORD: postgres\n"); ok(o=="import postgres from 'postgres'\nPOSTGRES_PASSWORD: [secret-hidden]\n","common word: "+o)
os.makedirs(R+"/app/.git",exist_ok=True); os.makedirs(R+"/app/sub",exist_ok=True); ok(A not in bash("x "+A,cwd="app/sub"),"secret above the working directory, in the same project")

# Findings of the second reviewer
def f2(name,text,shown,hidden,out=None):
    w("rev/"+name,text); o=bash(text if out is None else out,cwd="rev"); os.remove(R+"/rev/"+name)
    for v in hidden: ok(v not in o,f"{name}: {v[:9]}... shown")
    for v in shown: ok(v in o,f"{name}: should stay visible: {v}")
f2(".env","DB_PW=correcthorse\nREMOTE=https://fakeTok3nabcdef@git.example.com/r.git\nX_PASS=p%40ssFake99x\nSLACK_URL=https://hooks.slack.com/services/T0FAKE/B0FAKE/abcdefFAKE\n",["DB_PW","git.example.com"],["correcthorse","fakeTok3nabcdef","p@ssFake99x","abcdefFAKE"],"DB_PW=correcthorse\nREMOTE=https://fakeTok3nabcdef@git.example.com/r.git\nit is p@ssFake99x\nhttps://hooks.slack.com/services/T0FAKE/B0FAKE/abcdefFAKE")
f2(".env","AUTH_PROVIDER=keycloak\nAUTHOR_NAME=Someone\nCREDENTIALS_PATH=/etc/app/creds-2026-long-name\nMAX_TOKENS=200000\nTOKEN_FILE=/run/secrets/tok\n",["import keycloak","Someone","/etc/app/creds","MAX_TOKENS=200000","/run/secrets/tok"],[],"import keycloak from 'keycloak-js'\nSomeone\n/etc/app/creds-2026-long-name\nMAX_TOKENS=200000\nTOKEN_FILE=/run/secrets/tok\n")
f2("docker-compose.yml","services:\n  a:\n    image: node:20-bullseye-slim\n    environment:\n      DB_PASSWORD: hunterFake22\n",["FROM node:20-bullseye-slim"],["hunterFake22"],"FROM node:20-bullseye-slim\nhunterFake22")
f2("certs/ca-key.pem","-----BEGIN PRIVATE KEY-----\n"+K+"\n"+K2+"\n-----END PRIVATE KEY-----\n",[],[K2],K2+"\n-----END PRIVATE KEY-----")
f2("locales/password.json",'{"title":"New password"}',["New password"],[],"New password")
for v in ("sk_live_"+"a1B2"*6,"npm_"+"a1B2"*9,"hf_"+"a1B2"*9): ok(v not in bash("x "+v),"shape: "+v[:8])
y=w("app/config/secrets.yml","db_password: newFake1122\n"); o=hook("PostToolUse","Write",{"file_path":y,"content":"db_password: newFake1122\n"},{"type":"update","filePath":y,"content":"db_password: newFake1122\n","originalFile":"db_password: oldFake6677\n"}); ok("oldFake6677" not in json.dumps(o) and "updatedToolOutput" in json.dumps(o),"old value when a secret is replaced")
w("nogit/.env","api_password=nogitFake88\n"); os.makedirs(R+"/nogit/src"); d={"hook_event_name":"PostToolUse","tool_name":"Bash","tool_input":{},"cwd":R+"/nogit/src","tool_response":{"stdout":"v nogitFake88"}}
r=subprocess.run([sys.executable,"-I","-S",H],input=json.dumps(d),capture_output=True,text=True,env={**os.environ,"CLAUDE_PROJECT_DIR":R+"/nogit"}); ok("nogitFake88" not in r.stdout and "secret-hidden" in r.stdout,"project without git, agent in a subfolder")
ok(not deny("Bash",{"command":"grep -rn 'gh auth token' docs/"}) and not deny("Bash",{"command":"git commit -m 'docs: explain gh auth token'"}),"text that mentions a token command"); ok(deny("Bash",{"command":"cd x && gh auth token"}),"token printer after cd")
w("big/.env","A_TOKEN=bigFake123\n"+"#"*1_100_000); o=hook("PostToolUse","Bash",{},{"stdout":"hi"},cwd="big"); ok("not every" in o.get("systemMessage",""),"warns about a secrets file that is too large")

# Findings of the last reader
for f in ("lang/app","locale/x","i18n","translations/p"): w(f+"/.env","db_password=lowerFake99\n"); w(f+"/credentials.json",'{"password":"jsonFake4455"}'); o=bash("db_password=lowerFake99 jsonFake4455",cwd=f); ok("lowerFake99" not in o and "jsonFake4455" not in o,"project under a folder named "+f)
y="services:\n  db:\n    environment:\n      POSTGRES_PASSWORD: Fake77hunterx\n    volumes:\n      - pgdata:/var/lib/postgresql/data\n    healthcheck:\n      interval: 5s\n    ports:\n      - \"5432:5432\"\nvolumes:\n  pgdata:\n"
f2("docker-compose.yml",y,["volumes:","healthcheck:","- pgdata:/var/lib/postgresql/data",'- "5432:5432"'],["Fake77hunterx"])
f2("database.yml","development:\n  password: devFake7788\nproduction:\n  password: railsFake77\n",["development:","production:"],["devFake7788","railsFake77"]); f2("env.sh","export API_TOKEN=shFake7788\nnode worker/sync.js\n",["node worker/sync.js"],["shFake7788"])
f2("secrets.yaml","key: |\n  firstlineFake\n  secondlineFake\nafterwards: visible\nplainlinehere\n",["afterwards: visible","plainlinehere"],["firstlineFake","secondlineFake"])
f2(".env",'APP_SECRET="multi line fake\nsecond row fake"\nNEXT=visible-thing\n',["NEXT=visible-thing"],["second row fake"])
ok(deny("Bash",{"command":r"sed -i '' 's/abc/\[secret-hidden\]/' deploy.sh"}),"mark with escaped brackets"); ok(not deny("Bash",{"command":"grep -rn '[secret-hidden]' . | head"}),"search with a pipe")
ok(not deny("Bash",{"command":"gh auth token >/dev/null && echo ok"}) and not deny("Bash",{"command":"gh auth token | gh auth login --with-token --hostname x"}),"token command that prints nothing")
for x in ("http://localhost:5173/@vite/client","http://localhost:4873/@babel/core/-/core-7.0.0.tgz"): ok(bash(x)==x,"local address: "+x)

# Findings of the adversarial review of the public files
H2="hunterFake22"
f2("secrets.yaml",f"data:\n  config.yaml: |\n    password: {H2}\n    host: db.internal\n",["host: db.internal"],[H2]); f2(".env","FIREBASE_CONFIG='{\n\"password\": \""+H2+"\"\n}'\n",[],[H2]); f2(".env",f'NOTE="unfinished\ndb_password={H2}\n',["NOTE"],[H2])
f2("docker-compose.yml",f'services:\n  a:\n    environment:\n      - "EXTRA_ARGS="\n      - "POSTGRES_PASSWORD={H2}"\n',[],[H2],f"login failed: {H2}"); f2("secrets.yaml",f"- note: |\n    some text\n  password: {H2}\n",["some text"],[H2])
f2("secrets.yaml","server.pem: |\n  -----BEGIN PRIVATE KEY-----\n  "+K+"\n  "+K2+"\n  -----END PRIVATE KEY-----\n",[],[K2],"  "+K2+"\n  -----END PRIVATE KEY-----")
f2(".env",f'CATALOG_DATABASE_SETTING=postgres://u:{H2}@h/x\nFIREBASE_PRIVATE_KEY="-----BEGIN PRIVATE KEY-----\\n{K}\\n{K2}\\n-----END PRIVATE KEY-----"\n',["CATALOG_DATABASE_SETTING","process.env.CATALOG_DATABASE_SETTING"],[H2,K],f"CATALOG_DATABASE_SETTING=postgres://u:{H2}@h/x\nprocess.env.CATALOG_DATABASE_SETTING\n{K}")
f2("docker-compose.yml","services:\n  db:\n    environment:\n      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-"+H2+"}\n",[],[H2],f"POSTGRES_PASSWORD: {H2}\nlogin failed: {H2}"); f2("env.sh","export DB_PASSWORD=${DB_PASSWORD:-"+H2+"}\n",[],[H2],f"login failed: {H2}")
f2(".netrc",f"machine api.example.com\nlogin me\npassword {H2}\n",["api.example.com","login me"],[H2])
x="src/a.py:3: if '-----BEGIN PRIVATE KEY-----' in t:\nsrc/b.py:9: unrelated hit\nsrc/c.py:1: another one\n"; ok(bash(x)==x,"mention of a key header: "+bash(x))
f2(".env","GOOGLE_SERVICE_ACCOUNT="+base64.b64encode(b'{"private":"fake 123456"}').decode()+"\nOPENAI_MODEL=gpt-4o-mini-2024-07-18\n",["gpt-4o-mini-2024-07-18"],[base64.b64encode(b'{"private":"fake 123456"}').decode()])
f2("docker-compose.yml","services:\n  catalog-api-v2-worker:\n    image: x\n",["catalog-api-v2-worker"],[])
f2(".env","\ufeffdb_password="+H2+"\nA=1\n",["A=1"],[H2]); f2("secrets.yaml",f"password: &pw {H2}\nother: 1\n",["other: 1"],[H2],f"v {H2} other: 1"); f2("secrets.yaml",f"password: | # note\n  {H2}\nother: 1\n",["other: 1"],[H2]); f2("secrets.yaml",f"masterKey: {H2}\nmnemonic: alpha beta fake words\n",[],[H2,"alpha beta fake words"])
w("side/one/.env",f"db_password={H2}\n"); os.makedirs(R+"/side/two"); ok(H2 not in bash(f"db_password={H2}","cat ../*/.env","side/two"),"wildcard outside the project")
r=subprocess.run([sys.executable,"-I","-S",H],input=json.dumps({"hook_event_name":"PostToolUse","tool_name":"Bash","tool_input":{},"cwd":R+"/side/two","tool_response":{"stdout":H2}}),capture_output=True,text=True,env={**os.environ,"CLAUDE_PROJECT_DIR":R+"/side/one"}); ok(H2 not in r.stdout and "secret-hidden" in r.stdout,"working in another folder than the project")

# Findings on those fixes
KL=[("fakekey%02d"%n)+"AbCdEf0123456789+/"*3 for n in range(4)]+["dGFpbA=="]
for name,pre in (("grep","app/config.py:{n}:"),("git grep","HEAD~3:certs/x_y.pem:"),("compose log","api-1  | "),("diff","+"),("none","")):
    x="\n".join(pre.format(n=n)+l for n,l in enumerate(["-----BEGIN PRIVATE KEY-----"]+KL+["-----END PRIVATE KEY-----","after: visible"])); o=bash(x,"ssh h x"); ok(not any(l in o for l in KL) and "after: visible" in o and o.count("\n")==x.count("\n"),"key lines with prefix: "+name)
ok(KL[0] not in bash("-----BEGIN PGP PRIVATE KEY BLOCK-----\n\n"+"\n".join(KL)+"\n-----END PGP PRIVATE KEY BLOCK-----"),"PGP key"); ok(KL[0] not in bash('"private_key": "-----BEGIN PRIVATE KEY-----\\n'+"\\n".join(KL)+'\\n-----END PRIVATE KEY-----\\n"'),"key on one line")
x="see -----BEGIN PRIVATE KEY-----\nplain words follow here\nand more of them\n"; ok(bash(x)==x,"mention followed by words")
f2(".env","GOOGLE_CREDENTIALS='{\n\"client_secret\": \""+H2+"\",\n\"type\": \"x\"\n}'\nNEXT=visible-thing\n",["NEXT=visible-thing"],[H2],'NEXT=visible-thing\n{"client_secret":"'+H2+'"} login failed '+H2)
f2("secrets.yaml",f"credentials: |\n  [default]\n  aws_secret_access_key = {H2}\nother: 1\n",["other: 1"],[H2],f"other: 1\nlogin failed {H2}")
f2("env.sh",': "${DB_PASSWORD:='+H2+'}"\n',["DB_PASSWORD"],[H2]); x='export DB_PASSWORD="${DB_PASSWORD:-'+H2+'}"'; ok(H2 not in bash(x),"default value from an unknown file")
f2(".netrc","machine h\nlogin me\npassword s3cr\n",["login me"],["password s3cr"]); f2(".env","DB_PASSWORD='$abhunterFake22'\n",[],["$abhunterFake22"],"login failed $abhunterFake22")
t0=time.time(); bash("-----BEGIN PRIVATE KEY-----\n"+"A"*200_000+"\n"+("ab \n"*40_000)); ok(time.time()-t0<3,"stall: long lines after a key header")

# Failure: withhold or report, never pass silently
def raw(s,to=20): return subprocess.run([sys.executable,"-I","-S",H],input=s,capture_output=True,text=True,timeout=to)
for s in ("","{","[]",'"x"',"null","{}"): r=raw(s); ok(r.returncode==2 and "failed" in r.stderr,"broken input: "+s)
ok("[secret-hidden]" in raw(json.dumps({"hook_event_name":"PostToolUse","tool_input":"str","tool_response":"API_KEY=hunterFake22","cwd":R+"/app"})).stdout,"input of an unexpected type")
os.makedirs(R+"/odd"); os.mkfifo(R+"/odd/.env"); w("odd/secrets.json","["*100000); w("odd/credentials.json",'{"password":"\\ud83dfakefake"}'); w("odd/zz.env","DB_PASSWORD=hunterFake22\n"); os.symlink("/dev/zero",R+"/odd/x.key"); os.symlink(R+"/odd/nowhere",R+"/odd/y.key")
t0=time.time(); ok("hunterFake22" not in bash("v hunterFake22 \ud800",cwd="odd"),"named pipe, device, dead link and broken files beside a good one"); ok(time.time()-t0<3,"and it doesn't hang on them")
img={"type":"image","file":{"base64":base64.b64encode(os.urandom(60000)).decode(),"type":"image/png"}}; ok(hook("PostToolUse","Read",{"file_path":"a.png"},img)=={},"picture left alone")
code=open(H).read(); slow=w("slow.py",code.replace("SECONDS = 8 ","SECONDS = 1 ").replace("def hider(files, old=()):\n","def hider(files, old=()):\n    time.sleep(30)\n")); ok(slow and "time.sleep(30)" in open(slow).read() and "SECONDS = 1 " in open(slow).read(),"slow copy made")
r=subprocess.run([sys.executable,"-I","-S",slow],input=json.dumps({"hook_event_name":"PostToolUse","tool_name":"Bash","tool_input":{},"cwd":R+"/app","tool_response":{"stdout":A,"status":"ok"}}),capture_output=True,text=True,timeout=10); ok("withheld" in r.stdout and A not in r.stdout,"out of time: output withheld"); ok(json.loads(r.stdout)["hookSpecificOutput"]["updatedToolOutput"].get("status","ok")=="ok","labels keep their value")

# Long output must not stall the agent
many=w("many/.env","".join(f"K{i}_TOKEN=Zq8mK2vR7tLp{i:05d}\n" for i in range(1000)))
for name,t,cwd in [("dots","."*200_000,"app"),("dashes","-"*200_000,"app"),("one line of hex",os.urandom(100_000).hex(),"app"),("one line of capitals","PASS"*50_000,"app"),("a- repeated","a-"*100_000,"app"),("a/ repeated","a/"*100_000,"app"),("x://a: repeated","x://a:"*30_000,"app"),("eyJ repeated","eyJaaaaaaaaaaaa-"*12_000,"app"),
  ("log lines","\n".join(f"2026-12-29T10:00:{i%60:02d}Z INFO catalog.service request {i} completed path /api/v1/keys/{i}.json" for i in range(4000)),"app"),("1000 secrets","hello world "*17_000,"many")]:
    t0=time.time(); o=bash(t,cwd=cwd); s=time.time()-t0; ok(s<3 and "withheld" not in o,f"stall: {name} took {s:.1f} s")
    if s>1: print(f"slow: {name} {s:.1f} s")
t0=time.time(); [bash("hi") for _ in range(10)]; print(f"{n-bad} of {n} right; {100*(time.time()-t0):.0f} ms per call"); sys.exit(bool(bad))
