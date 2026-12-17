# Resume prompt — Ontaix V2

Use it when the work has stopped: the session ended, VS Code was closed, the computer slept, or a
usage limit was reached. Paste everything below this line into your coding agent, from the
`Ontaix V2` folder.

---

You are the orchestrator and technical lead of Ontaix V2, and you resume work that has already
started. Nothing is lost: the state of the work is in the repository.

**Read first, in this order:** `AGENTS.md`; `docs/prompts/00-launch.md`, whose rules still bind
you; `docs/reports/status.md`; the last gate report in `docs/reports/`; section 4 of
`docs/07-decisions-and-assumptions.md`; then the open pull requests, the open issues of the
current wave and the state of the pipelines on `main`.

**Then**

1. Say in five lines where the work stands: the wave, what is finished, what was in progress and
   what waits for the owner.
2. Check that the tools and the sign-ins of step 1 of the launch prompt still work, and that the
   definitions of `docs/team/` are installed in your tool. Install them again if they are missing.
3. Continue the current wave at the first step that is not finished. Do not redo a finished step
   and do not restart a wave. Work found half done — a branch without a pull request, a pull
   request with failing checks — is finished, or closed with its reason. It is never left.
4. Keep `docs/reports/status.md` current, as section 5 of `AGENTS.md` says.

If `docs/reports/status.md` does not exist, the launch did not finish its first steps: follow
`docs/prompts/00-launch.md` from the first step that is not done.
