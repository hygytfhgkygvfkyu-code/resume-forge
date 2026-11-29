# 用一个真实模板跑一遍完整链路：inspect -> edit --check -> verify
# 用法：python examples/demo.py "..\刘露-COO实习生-简历.docx"
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable


def run(*args):
    result = subprocess.run([PY, "-m", "resumeforge", *args], cwd=ROOT,
                            capture_output=True, text=True, encoding="utf-8")
    return result.returncode, (result.stdout or "") + (result.stderr or "")


def main(source: str) -> int:
    work = ROOT / ".demo"
    work.mkdir(exist_ok=True)

    profile = work / "profile.json"
    code, out = run("inspect", source, "-o", str(profile))
    print(out.strip())
    if code:
        return code

    spec = {
        "boxes": [{
            "match": "办公软件",
            "set": {"0": "办公软件：熟练 Word / Excel / PowerPoint（数据录入、表格统计）"},
        }]
    }
    edits = work / "edits.json"
    edits.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    target = work / "edited.docx"

    code, out = run("edit", source, "--edits", str(edits), "-o", str(target), "--check")
    print(out.strip())
    if code:
        return code

    code, out = run("verify", str(target))
    print(out.strip())
    return code


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else "初始简历.docx"))
