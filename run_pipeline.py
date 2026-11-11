"""Run health_check → get_post_urls → access_url → process_arxiv in sequence."""
import subprocess
import sys

STEPS = ["health_check.py", "get_post_urls.py", "access_url.py", "process_arxiv.py"]

if __name__ == "__main__":
    for step in STEPS:
        print(f"\n=== {step} ===")
        rc = subprocess.run([sys.executable, step]).returncode
        # process_arxiv returns 1 on quarantine — that's a signal, not a hard stop
        if rc != 0 and step != "process_arxiv.py":
            print(f"✗ {step} failed (exit {rc}); stopping.")
            sys.exit(rc)
    print("\n✓ Pipeline complete — see data/ for outputs.")