import os
import subprocess


def test_scan_script_warns_when_bx_fails(tmp_path):
    shim = tmp_path / "bin"
    shim.mkdir()
    (shim / "bx").write_text("#!/bin/sh\nexit 1\n")
    os.chmod(shim / "bx", 0o755)
    env = dict(os.environ, PATH=f"{shim}:{os.environ['PATH']}", FRESHNESS="pw")
    repo = os.getcwd()
    p = subprocess.run([f"{repo}/scripts/announce-scan.sh"], env=env,
                       capture_output=True, text=True, timeout=60, cwd=repo)
    assert p.returncode == 0
    cand = p.stdout.strip().split(": ")[-1].strip()
    out = open(f"{repo}/{cand}").read()
    assert "(bx search failed for" in out
