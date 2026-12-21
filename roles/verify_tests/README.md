# Verify JUnit tests Role

This role takes a list of expected results per filename and verifies their
_inclusion_ into a list of actual results.

For example, you could provide just two tests to verify against a JUnit file with hundreds of tests. If these expected tests are in the list of the actual results, the job will pass. If they're absent, or the results for them differ from the expected, the job will fail.

Every failing testcase of a JUnit file that is not matched by any expectation of any `tests_to_verify` entry is annotated in place with a testcase-level `ignored` property set to `true`, so it stays visible in the uploaded JUnit reports but does not block the job. Expected-but-mismatched testcases matched by a mandatory expectation still fail the job. Before a report is annotated, the original file is backed up next to it as `<name>.txt` so a run can be reverted and the two versions compared.

Name                  | Default      | Description
--------------------- | ------------ | -------------
tests_to_verify       | undefined    | There is a complex list of expected results, where each element contains a JUnit filename (supports globbing) and a corresponding list of expected results. A sublist of expected results could include one or more pairs of 'testcase name' and 'passed'/'failed'. Each entry also accepts the optional keys described below.
skip_absent_testfiles | false        | Use this option to prevent the verification process from failing if the JUnit file listed in the expected results is not present.

### Optional per-entry keys

Each `tests_to_verify` entry accepts the following optional keys:

Key       | Type | Default | Description
--------- | ---- | ------- | -----------
mandatory | bool | true    | When set to `false`, expectations that are not met for this entry do not fail the job. The corresponding failing testcases are annotated in place in the JUnit file with a testcase-level `ignored` property set to `true` (and a `ticket` property when `ticket` is provided), so the tolerated failures are visible in the uploaded JUnit reports. Expected-but-absent testcases still fail the job, and so does a failing testcase whose mandatory expectation of another entry covering the same report is not met, whatever the entry order.
ticket     | str  | unset   | Tracking ticket stored as a `ticket` property on every testcase marked as ignored. It documents why the failure is tolerated.

```yaml
# Example of an entry with non-mandatory expectations. The failures of the
# test cases below do not fail the job and are marked as ignored in the
# JUnit file, with a reference to the tracking ticket.
tests_to_verify:
  - filename: "cnf_cert_results.xml"
    mandatory: false
    ticket: "TEAM-1234"
    expected_results:
      - testcase: 'TestKnownFlaky'
        passed: True
      - testcase: 'TestFeatureNotYetSupported'
        passed: True
```

```yaml
# Example of the list of expected results per file (supports globbing).
# expected_results/testcase could contain Python regex.
# Please use single quotes with regex to avoid Python/Ansible syntax interference.
tests_to_verify:
  - filename: "preflight_container_simple-demo-operator_0.0.6_kube-rbac-proxy_results-junit.xml"
    expected_results:
      - testcase: 'Has\w+Tag'
        passed: True
      - testcase: 'LayerCountAcceptable'
        passed: True
      - testcase: 'RunAsNonRoot'
        passed: True
  - filename: "preflight_container_simple-demo-operator_0.0.6_simple-demo-operator_*_results-junit.xml"
    expected_results:
      - testcase: '[a-zA-Z]+'
        passed: True
      - testcase: 'HasUniqueTag'
        passed: True
      - testcase: 'Has*'
        passed: True
      - testcase: 'Run[a-zA-Z]{5}Root'
        passed: True
      - testcase: 'BasedOnUbi'
        passed: True
  - filename: "preflight_operator_simple-demo-operator_0.0.6_results-junit.xml"
    expected_results:
      - testcase: '[a-zA-Z0-9]+'
        passed: True
```
