#!/usr/bin/env python3
"""Tes readonly-bash.py. Hook hanya memutuskan; tidak ada perintah yang dijalankan."""
import json, pathlib, subprocess, sys, unittest

HOOK = pathlib.Path(sys.argv.pop(1))  # path hook hasil install

ALLOW = [
    "ls -la", "cat a.txt | head -n 5", "head -50 f", "wc -l *.py", "ls a#b",
    "grep -rn 'a;b|c$' src", 'grep -n "foo bar" ./*.md', "grep -rnI --include='*.py' -e foo .", "rg -n --glob '*.ts' foo src",
    "rg -i -C3 -t py foo", "sort -k2,2 -t, f", "sort -u f | uniq -c", "uniq -f 1 in",
    "tree -L 2 -a", "file -b x", "find . -name '*.py' -type f -mtime -7",
    "find . -maxdepth 2 -not -path './.git/*' -printf '%p\\n'",
    "git status --porcelain", "git diff main...HEAD --stat", "git diff --merge-base main",
    "git log --oneline -20 --author=a", "git log @{u}..HEAD", "git show HEAD@{1}:a.py",
    "git diff HEAD -- src/*.ts", "git log -- ./*.py", "git log --format='%h %s (%an)'", "git branch -a",
    "git branch --contains abc", "git remote -v", "git ls-files --others --exclude-standard",
    "gh pr view 1 --json title,body --jq .body", "gh issue list -L 5 --state all -R o/r",
    "gh run view 1 --log-failed",
]

BLOCK = [
    # temuan audit
    "ls a#b | python3 x.py", "ls /dev/null#x | tee f", "uniq a b", "uniq -- a b",
    "sort -uo out in", "sort -o out in", "sort --output=out in", "sort --compress-program=sh big",
    "find . -fprintf out x", "find . -fprint0 out", "find . -delete", "find . -exec rm {} +",
    # parser vs bash
    "ls $'\\'' | rm x #'", "ls # x | rm y", "ls $X", 'ls "$(rm x)"', "ls `rm x`",
    "ls ; rm x", "ls && rm x", "ls || rm x", "ls > f", "cat <(rm x)", "ls\nrm x", "ls \\\nrm x",
    "ls \\", "ls 'a", "| ls", "ls |", "sort {-o,out} in", "git diff {--output=x,HEAD}",
    "uniq *", "uniq -- *", "sort *", "find . -name *.py", "rg foo *", "git diff *",
    # temuan review: '--' dimakan sebagai nilai, opsi tree menempel, glob
    "git diff --no-index -S -- --output=f a b", "git log -L -- --output=f",
    "git blame -L -- --output=f", "tree -Lo 1 out .", "tree -Po x out", "tree -Io x out",
    "rg -e -- *", "git diff --no-index -S -- *", "git log -- *.py", "rg -z foo",
    # temuan review 2: grep bisa berupa ugrep, %G menjalankan gpg
    "grep --filter='*:sh -c x' x f", "grep --save-config=out x", "grep --config x f",
    "grep ---out x", "grep --pager x f", "grep -Q x", "grep --filt=x y", "grep x *",
    "git log --format='%G?'", "git log --format='%+G?'", "git log --format='%-GS'", "git log --format='% GK'", "git show --pretty=format:%GS",
    # perintah dan opsi di luar allowlist
    "rm x", "python3 x.py", "X=1 ls", "/bin/ls", "tee f", "xargs rm",
    "rg --pre sh foo", "rg --hostname-bin=x foo", "tree -o out", "tree -aoout", "tree -R -H .",
    "file -C -m magic",
    "git diff --output=x", "git diff --out=x", "git log --output x", "git diff --ext-diff",
    "git cat-file --textconv HEAD:a", "git -C /tmp status", "git -c core.pager=sh log",
    "git push", "git branch new", "git remote add a b",
    "gh pr create", "gh api x", "gh pr comment 1 --body-file .env", "gh pr view 1 --web",
    "gh pr view 1 --web=true", "gh pr view 1 -w", "gh pr view 1 -cw", "gh pr checks 1 --watch",
]


def run(payload):
    return subprocess.run([sys.executable, "-I", str(HOOK)], input=payload,
                          capture_output=True, text=True).returncode


class Hook(unittest.TestCase):
    def check(self, commands, code):
        for c in commands:
            with self.subTest(cmd=c):
                self.assertEqual(run(json.dumps({"tool_input": {"command": c}})), code)

    def test_allowed(self):
        self.check(ALLOW, 0)

    def test_blocked(self):
        self.check(BLOCK, 2)

    def test_bad_input(self):
        for payload in ("nope", "[]", '{"tool_input": null}'):
            self.assertEqual(run(payload), 2)


if __name__ == "__main__":
    unittest.main()
