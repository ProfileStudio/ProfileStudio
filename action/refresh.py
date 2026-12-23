"""The work of action.yml: generate the profile and commit it only when it changed.

Everything comes from REFRESH_* environment variables (see action.yml). Standard library only.
"""
import os
import subprocess
import sys
from pathlib import Path

GENERATOR = Path(__file__).resolve().parent.parent / "plugin" / "skills" / "github-profile" / "scripts" / "generate.py"
OUTPUTS = ("assets", "README.md", "data/icons")  # everything a commit of the Action may hold
AUTHOR = ("-c", "user.name=github-actions[bot]",
          "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com")
ATTEMPTS = 3


class RefreshError(Exception):
    """The run cannot go on. The message says why."""


def git(root, *args, check=True):
    result = subprocess.run(["git", "-C", str(root), *args], capture_output=True, encoding="utf-8", errors="replace")
    if check and result.returncode:
        raise RefreshError(f"git {' '.join(args)} failed:\n{result.stderr.strip()}")
    return result


def output_paths(root):
    """The OUTPUTS with files git can take: it rejects an empty or ignored folder in a commit."""
    return [p for p in OUTPUTS
            if git(root, "ls-files", "--cached", "--others", "--exclude-standard", "--", p).stdout]


def refresh(root, generate, commit=True, message="chore: refresh profile cards"):
    """Runs generate(root) and commits what changed. Returns (changed, pushed SHA or "")."""
    if not commit:
        generate(root)
        paths = output_paths(root)
        return bool(paths and git(root, "status", "--porcelain", "--", *paths).stdout), ""

    branch = git(root, "symbolic-ref", "--quiet", "--short", "HEAD", check=False).stdout.strip()
    if not branch:
        raise RefreshError("No branch is checked out, so there is nowhere to push. Run the workflow on a branch.")
    if git(root, "status", "--porcelain", "--untracked-files=no").stdout:
        raise RefreshError("The repository has uncommitted changes; run the Action right after actions/checkout.")

    for attempt in range(1, ATTEMPTS + 1):
        base = git(root, "rev-parse", "HEAD").stdout.strip()
        generate(root)
        paths = output_paths(root)
        if paths:
            git(root, "add", "--all", "--", *paths)
        if not paths or not git(root, "diff", "--cached", "--quiet", "--", *paths, check=False).returncode:
            return False, ""
        git(root, *AUTHOR, "commit", "--quiet", "-m", message, "--", *paths)
        push = git(root, "push", "origin", f"HEAD:refs/heads/{branch}", check=False)
        if not push.returncode:
            return True, git(root, "rev-parse", "HEAD").stdout.strip()
        git(root, "fetch", "--quiet", "origin", f"refs/heads/{branch}")
        if git(root, "rev-parse", "FETCH_HEAD").stdout.strip() == base:  # nobody pushed: something else is wrong
            raise RefreshError(f"git push was rejected:\n{push.stderr.strip()}")
        print(f"{branch} moved during the run (attempt {attempt} of {ATTEMPTS}); generating again on top of it.")
        git(root, "reset", "--quiet", "--hard", "FETCH_HEAD")  # drops only the commit made above
    raise RefreshError(f"{branch} kept moving; nothing was pushed. Run the workflow again.")


def generator_env(environ, token):
    """The environment of the generator: the data token as GH_TOKEN and no other token."""
    env = {k: v for k, v in environ.items() if not k.startswith("REFRESH_") and k not in ("GH_TOKEN", "GITHUB_TOKEN")}
    env["GH_TOKEN"] = token
    return env


def skip_reason(token, workflow_token, commit):
    """Why this run must not publish numbers, or None."""
    if not token:
        return ("No token was given, so the profile was not updated. Add a read-only personal token as the "
                "PROFILE_TOKEN secret and pass it as `token`.")
    if commit and token == workflow_token:
        return ("`token` is the workflow's GITHUB_TOKEN, which only belongs to this repository and would publish "
                "lower numbers, so the profile was not updated. Use a read-only personal token.")
    return None


def write_outputs(path, **values):
    if path:
        with open(path, "a", encoding="utf-8") as out:
            out.write("".join(f"{key}={value}\n" for key, value in values.items()))


def main(environ=os.environ, generator=GENERATOR):
    # Taken out of the environment so that git, and anything it starts, never sees the tokens.
    token = environ.pop("REFRESH_TOKEN", "").strip()
    workflow_token = environ.pop("REFRESH_WORKFLOW_TOKEN", "")
    commit_input = environ.get("REFRESH_COMMIT", "true").strip().lower()
    if commit_input not in ("true", "false"):
        sys.exit("::error title=ProfileStudio::commit must be true or false.")
    commit = commit_input == "true"
    outputs = environ.get("GITHUB_OUTPUT")

    reason = skip_reason(token, workflow_token, commit)
    if reason:
        print(f"::warning title=ProfileStudio::{reason}")
        write_outputs(outputs, changed="false", skipped="true", commit="")
        return

    root = Path(environ.get("REFRESH_PATH") or ".").resolve()
    env = generator_env(environ, token)

    def generate(folder):
        sys.stdout.flush()  # keeps the log in order
        if subprocess.run([sys.executable, str(generator), "--root", str(folder)], env=env).returncode:
            raise RefreshError("The generator failed; see its message above.")

    try:
        changed, sha = refresh(root, generate, commit,
                               environ.get("REFRESH_MESSAGE") or "chore: refresh profile cards")
    except RefreshError as error:
        print(error)
        sys.exit("::error title=ProfileStudio::The profile was not updated; the log above says why.")
    print(f"Pushed {sha}" if sha else "Changes generated, not committed." if changed else "Nothing changed.")
    write_outputs(outputs, changed=str(changed).lower(), skipped="false", commit=sha)


if __name__ == "__main__":
    main()
