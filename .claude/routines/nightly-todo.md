# Nightly todo routine

Run daily by the "homekube-main - nightly todo" Claude Code routine. The routine prompt is:

```
Follow the instructions in .claude/routines/nightly-todo.md. You are authorised to create the branch, commit, push it and open the PR described there. Never push to main or merge.
```

The authorisation has to be in the routine prompt: the cloud session's permission check does not treat this file as a request from the user.

## Routine settings

| Setting       | Value                                                                 |
|---------------|-----------------------------------------------------------------------|
| Trigger       | `trig_01TrV6VfMXKVEGr9cdMVw4EL`                                       |
| Schedule      | `0 14 * * *`: 14:00 UTC daily (00:00 AEST, next day)                   |
| Model         | claude-opus-5-5                                                       |
| Allowed tools | Bash, Read, Write, Edit, Glob, Grep, WebFetch, WebSearch              |
| Environment   | `claude-code-homekube-main`, see [cloud-environment.md](cloud-environment.md)          |
| Source        | `jangroth/homekube-main`                                              |

## Prompt

GraphQL is blocked in cloud sessions, so `gh issue list` / `gh pr list` fail; use `gh api` (REST).

1. Attach the tracker repo for API access: `add_repo` with owner `jangroth`, repo `homekube`, access `push`.
2. Fetch open issues labelled `ready-for-agent` and `repo:homekube-main` from the tracker: `gh api "repos/jangroth/homekube/issues?state=open&labels=ready-for-agent,repo:homekube-main&per_page=100" --jq '[.[] | {number, title, body}]'`
3. Fetch open PRs in this repo: `gh api "repos/jangroth/homekube-main/pulls?state=open&per_page=100" --jq '[.[] | {number, branch: .head.ref, body}]'`
4. Exclude issues already in flight. An issue is in flight if an open PR's branch matches `auto/issue-<number>-*` or its body references it (e.g. `Closes jangroth/homekube#<number>` or `jangroth/homekube#<number>`).
5. Pick one remaining issue at random. If none are eligible, exit cleanly with a summary of what was checked.
6. Create a new branch named `auto/issue-<number>-<slug>` from `origin/main`.
7. Implement the fix following CLAUDE.md and the tracker repo's ADRs it points to: playbooks keep their numbered run order, and versions live only in `ansible/group_vars/all.yml`, which Renovate owns.
8. Verify Ansible changes: from `ansible/`, run `uv run ansible-playbook --syntax-check <playbook>` for each touched playbook (for a role change, the playbooks that use the role), then `uv run ansible-lint ansible` from the repo root. Never run a playbook for real; this environment has no access to the pis.
9. Open a PR with `Closes jangroth/homekube#<number>` in the body. Assign it to jangroth and leave it open for jangroth to review and merge.
10. Do not modify this file, `cloud-environment.md` or `scripts/cloud/setup.sh` unless the issue explicitly asks for it.
