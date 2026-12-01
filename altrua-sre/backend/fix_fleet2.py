
file_path = r"E:\altrua-sre\frontend\src\CloudFleet.jsx"
with open(file_path, "r") as f: content = f.read()

import re
content = re.sub(
    r"<span className=\{.*?lex items-center gap-1\.5 text-\[10px\] uppercase font-bold \}>",
    r"<span className={`flex items-center gap-1.5 text-[10px] uppercase font-bold ${server.status === \"TERMINATED\" ? \"text-red-500\" : \"text-emerald-500\"}`}>",
    content
)
content = re.sub(
    r"<div className=\{w-1\.5 h-1\.5 rounded-full \}></div>",
    r"<div className={`w-1.5 h-1.5 rounded-full ${server.status === \"TERMINATED\" ? \"bg-red-500\" : \"bg-emerald-500 animate-pulse\"}`}></div>",
    content
)

with open(file_path, "w") as f: f.write(content)
print("Fixed CloudFleet.jsx")

