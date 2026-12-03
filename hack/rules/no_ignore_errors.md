# redhat-ci-no-ignore-errors

This rule forbids the use of `ignore_errors` on tasks.

The stock `ignore-errors` rule from ansible-lint does not report
`ignore_errors: true` on tasks that register their result (for example a
retrying or polling task), so `ignore_errors` can quietly survive the lint
run. This rule closes that gap: it flags `ignore_errors` on **every** task,
including tasks using `register`, `retries` and `until`, and on `block:`
constructs.

Errors are expected to be handled precisely with `failed_when`, or with
`block`/`rescue` when cleanup or a different code path is needed.

## Problematic Code

```yaml
---
- name: Run the comparison
  ansible.builtin.shell: ./kubectl-cluster_compare -v -r {{ cc_reference }}
  register: _cc_cc_output
  retries: 3
  delay: 5
  until: _cc_cc_output.rc == 0
  ignore_errors: true  # <-- errors are ignored on every attempt
```

## Correct Code

```yaml
---
- name: Run the comparison
  ansible.builtin.shell: ./kubectl-cluster_compare -v -r {{ cc_reference }}
  register: _cc_cc_output
  retries: 3
  delay: 5
  until: _cc_cc_output.rc == 0
  failed_when: false  # <-- the run is best effort, its result is inspected later
```
