"""Static check of a generated Ansible playbook before it can be shown or run.

The LLM writes the playbook text, so it is treated as untrusted input:
it must be valid YAML with the shape of a playbook, and it must not
contain destructive commands.
"""

import re

import yaml

# Patterns that must never appear in a generated playbook.
FORBIDDEN_PATTERNS: list[tuple[str, str]] = [
    (r"\brm\s+-[a-z]*r[a-z]*f|\brm\s+-[a-z]*f[a-z]*r", "recursive forced delete (rm -rf)"),
    (r"\bmkfs(\.\w+)?\b", "formatting a filesystem (mkfs)"),
    (r"\bdd\s+if=", "raw disk write (dd)"),
    (r"\bdrop\s+(database|table|schema)\b", "dropping a database object"),
    (r"\btruncate\s+table\b", "truncating a table"),
    (r">\s*/dev/sd[a-z]", "writing to a raw disk device"),
    (r"\bshutdown\b|\bpoweroff\b|\bhalt\b", "powering off the host"),
    (r"(curl|wget)[^\n|]*\|\s*(sudo\s+)?(ba)?sh", "piping a download into a shell"),
    (r":\(\)\s*\{", "fork bomb"),
    (r"\bchmod\s+-R\s+777\s+/", "opening permissions on the whole filesystem"),
    (r"\biptables\s+-F\b", "flushing firewall rules"),
]


def check_playbook(yaml_text: str) -> list[str]:
    """Return a list of problems found in the playbook. Empty list means it passed."""
    problems: list[str] = []
    text = (yaml_text or "").strip()
    # Some models write the two characters "\\n" instead of real line breaks
    if "\\n" in text:
        text = text.replace("\\n", "\n")
    if not text:
        return problems

    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        return [f"Generated playbook is not valid YAML ({str(exc).splitlines()[0]})"]

    if not isinstance(data, list) or not data or not all(isinstance(p, dict) for p in data):
        problems.append("Generated playbook is not a list of plays")
    else:
        for play in data:
            if "hosts" not in play:
                problems.append("A play in the generated playbook has no 'hosts' field")
            tasks = play.get("tasks") or []
            for task in tasks if isinstance(tasks, list) else []:
                if not isinstance(task, dict):
                    continue
                for module in ("ansible.builtin.file", "file"):
                    args = task.get(module)
                    if isinstance(args, dict) and str(args.get("state", "")).lower() == "absent":
                        problems.append("Generated playbook deletes files (file module with state: absent)")

    lowered = text.lower()
    for pattern, meaning in FORBIDDEN_PATTERNS:
        if re.search(pattern, lowered):
            problems.append(f"Generated playbook contains a forbidden operation: {meaning}")

    return problems
