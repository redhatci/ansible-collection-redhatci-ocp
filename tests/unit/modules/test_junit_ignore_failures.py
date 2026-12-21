#
# Copyright (C) 2026 Red Hat, Inc.
#
# Licensed under the Apache License, Version 2.0 (the "License"); you may
# not use this file except in compliance with the License. You may obtain
# a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or in writing, software distributed under
# the License is distributed on an "AS IS" BASIS, WITHOUT WARRANTIES OR
# CONDITIONS OF ANY KIND, either express or implied. See the License for the
# specific language governing permissions and limitations under the License.
from __future__ import (absolute_import, division, print_function)
__metaclass__ = type
import json
import os
import re

import pytest

from ansible.module_utils import basic
from ansible_collections.redhatci.ocp.plugins.modules import junit_ignore_failures

FIXTURE = os.path.join(
    os.path.dirname(__file__), "..", "data", "test_junit2dict_input.xml"
)

FAILURE = {
    "failed_expectation": {"testcase": "test_fail.*", "passed": True},
    "actual_result": {"testcase": "test_failing", "passed": False},
}

ABSENT = {
    "expected_testcase_absent": {"testcase": "test_absent", "passed": True},
}


@pytest.fixture
def junit_file(tmp_path):
    target = tmp_path / "junit.xml"
    with open(FIXTURE, "r") as fd:
        target.write_text(fd.read())
    return str(target)


def read_properties(path):
    from junitparser import JUnitXml, Properties

    xml = JUnitXml.fromfile(path)
    result = {}
    for suite in xml:
        for case in suite:
            props = case.child(Properties)
            result[case.name] = (
                {p.name: p.value for p in props} if props is not None else {}
            )
    return result


def read_suite_counts(path):
    from junitparser import JUnitXml

    xml = JUnitXml.fromfile(path)
    return [
        (suite.name, suite.tests, suite.failures, suite.errors, suite.skipped)
        for suite in xml
    ]


def run_module(args, monkeypatch, tmp_path):
    results = {}

    def exit_json(self, **kwargs):
        results.update(kwargs)
        raise SystemExit(0)

    def fail_json(self, **kwargs):
        results.update(kwargs)
        results["exception_raised"] = True
        raise SystemExit(1)

    monkeypatch.setattr(basic.AnsibleModule, "exit_json", exit_json)
    monkeypatch.setattr(basic.AnsibleModule, "fail_json", fail_json)
    args["_ansible_check_mode"] = args.get("_ansible_check_mode", False)
    basic._ANSIBLE_ARGS = json.dumps({"ANSIBLE_MODULE_ARGS": args}).encode("utf-8")
    try:
        junit_ignore_failures.main()
    except SystemExit:
        pass
    return results


def test_annotate_failure(junit_file, monkeypatch, tmp_path):
    results = run_module(
        {"path": junit_file, "failures": [FAILURE], "ticket": "TEAM-1"},
        monkeypatch,
        tmp_path,
    )
    assert results["changed"] is True
    assert results["annotated"] == ["test_failing"]

    properties = read_properties(junit_file)
    assert properties["test_failing"]["ignored"] == "true"
    assert properties["test_failing"]["ticket"] == "TEAM-1"
    # non matching testcases are untouched
    assert properties["test_passing"] == {}
    assert properties["test_ignored_failing"] == {"ignored": "True"}
    assert properties["test_ignored_other_property"]["ignored"] == "false"


def test_failure_element_and_counts_preserved(junit_file, monkeypatch, tmp_path):
    before_counts = read_suite_counts(junit_file)
    run_module(
        {"path": junit_file, "failures": [FAILURE]}, monkeypatch, tmp_path
    )
    assert read_suite_counts(junit_file) == before_counts

    with open(junit_file, "r") as fd:
        content = fd.read()
    assert '<failure message="assertion failed" type="failure">boom</failure>' in content
    assert '<failure message="known flake" type="failure">flake</failure>' in content


def test_idempotent(junit_file, monkeypatch, tmp_path):
    run_module(
        {"path": junit_file, "failures": [FAILURE], "ticket": "TEAM-1"},
        monkeypatch,
        tmp_path,
    )
    results = run_module(
        {"path": junit_file, "failures": [FAILURE], "ticket": "TEAM-1"},
        monkeypatch,
        tmp_path,
    )
    # the already ignored testcase is not re-annotated and not reported
    assert results["changed"] is False
    assert results["annotated"] == []


def test_check_mode_writes_nothing(junit_file, monkeypatch, tmp_path):
    with open(junit_file, "r") as fd:
        before = fd.read()
    results = run_module(
        {"path": junit_file, "failures": [FAILURE], "_ansible_check_mode": True},
        monkeypatch,
        tmp_path,
    )
    assert results["changed"] is True
    assert results["annotated"] == ["test_failing"]
    with open(junit_file, "r") as fd:
        assert fd.read() == before


def test_absent_expectations_are_skipped(junit_file, monkeypatch, tmp_path):
    results = run_module(
        {"path": junit_file, "failures": [ABSENT]}, monkeypatch, tmp_path
    )
    assert results["changed"] is False
    assert results["annotated"] == []
    assert read_properties(junit_file)["test_failing"] == {}


def test_no_ticket_property_without_ticket(junit_file, monkeypatch, tmp_path):
    run_module(
        {"path": junit_file, "failures": [FAILURE]}, monkeypatch, tmp_path
    )
    properties = read_properties(junit_file)
    assert properties["test_failing"] == {"ignored": "true"}


def test_already_ignored_testcase_is_not_reannotated(junit_file, monkeypatch, tmp_path):
    failure = {
        "failed_expectation": {"testcase": "test_ignored_failing", "passed": True},
        "actual_result": {"testcase": "test_ignored_failing", "passed": False},
    }
    results = run_module(
        {"path": junit_file, "failures": [failure], "ticket": "TEAM-2"},
        monkeypatch,
        tmp_path,
    )
    assert results["changed"] is False
    assert results["annotated"] == []
    # the existing waiver (ignored property and value) is left untouched
    properties = read_properties(junit_file)
    assert properties["test_ignored_failing"] == {"ignored": "True"}
    assert "ticket" not in properties["test_ignored_failing"]


def test_duplicated_expectations_annotate_each_testcase_once(
    junit_file, monkeypatch, tmp_path
):
    results = run_module(
        {"path": junit_file, "failures": [FAILURE, FAILURE]}, monkeypatch, tmp_path
    )
    assert results["changed"] is True
    assert results["annotated"] == ["test_failing"]


def test_annotate_failures_pure_function():
    with open(FIXTURE, "rb") as fd:
        text = fd.read()
    changed, names, out = junit_ignore_failures.annotate_failures(
        text, [FAILURE, ABSENT], "TEAM-1"
    )
    assert changed is True
    assert names == ["test_failing"]
    assert 'name="ignored" value="true"' in out
    assert 'name="ticket" value="TEAM-1"' in out

    changed2, names2, out2 = junit_ignore_failures.annotate_failures(
        out.encode("utf-8"), [FAILURE, ABSENT], "TEAM-1"
    )
    assert changed2 is False
    assert names2 == []
    assert out2 == out


def test_annotate_failures_rejects_str():
    with open(FIXTURE, "r") as fd:
        text = fd.read()
    with pytest.raises(TypeError):
        junit_ignore_failures.annotate_failures(text, [FAILURE])


def test_passing_testcase_is_not_annotated(junit_file, monkeypatch, tmp_path):
    # an expectation expecting a failure matched by a passing testcase
    # must not produce a waiver record
    failure = {
        "failed_expectation": {"testcase": "test_passing", "passed": False},
        "actual_result": {"testcase": "test_passing", "passed": True},
    }
    results = run_module({"path": junit_file, "failures": [failure]}, monkeypatch, tmp_path)
    assert results["changed"] is False
    assert results["annotated"] == []
    assert read_properties(junit_file)["test_passing"] == {}


def test_exact_anchored_pattern_matches_only_the_exact_testcase(
    junit_file, monkeypatch, tmp_path
):
    # a fully escaped anchored pattern (as produced by the
    # regex_unmatched_failures filter) is matched with a set: it annotates
    # its own testcase only, never a longer name sharing a prefix
    failure = {
        "failed_expectation": {"testcase": "\\Atest_failing\\Z", "passed": True},
        "actual_result": {"testcase": "test_failing", "passed": False},
    }
    results = run_module(
        {"path": junit_file, "failures": [failure]}, monkeypatch, tmp_path
    )
    assert results["changed"] is True
    assert results["annotated"] == ["test_failing"]
    properties = read_properties(junit_file)
    assert properties["test_failing"]["ignored"] == "true"


def test_exact_anchored_pattern_expecting_failure_does_not_annotate(
    junit_file, monkeypatch, tmp_path
):
    # an exact name expecting a failure (matching the testcase status) is
    # not a waiver
    failure = {
        "failed_expectation": {"testcase": "\\Atest_failing\\Z", "passed": False},
        "actual_result": {"testcase": "test_failing", "passed": False},
    }
    results = run_module(
        {"path": junit_file, "failures": [failure]}, monkeypatch, tmp_path
    )
    assert results["changed"] is False
    assert results["annotated"] == []
    assert read_properties(junit_file)["test_failing"] == {}


def test_regex_pattern_with_metacharacters_still_matches(
    junit_file, monkeypatch, tmp_path
):
    # regex matching is reserved for the configured patterns using regular
    # expressions
    failure = {
        "failed_expectation": {"testcase": "^test_.*ing$", "passed": True},
        "actual_result": {"testcase": "test_failing", "passed": False},
    }
    results = run_module(
        {"path": junit_file, "failures": [failure]}, monkeypatch, tmp_path
    )
    assert results["changed"] is True
    assert results["annotated"] == ["test_failing"]


def test_anchored_selectors_of_names_with_metacharacters_use_exact_lookup(
    tmp_path, monkeypatch
):
    # Testcase names containing spaces, brackets and hyphens produce
    # fully escaped synthetic patterns whose literal name cannot be
    # reconstructed from the pattern (re.escape of the escaped text adds
    # another layer of backslashes): the literal name carried by the
    # entry keeps them on the exact-lookup fast path instead of the
    # per-testcase regex scan.
    names = [
        "[sig-network] Test A",
        "[sig-arch] Life-cycle -- test",
        "Test-with-hyphen",
    ]
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<testsuites disabled="0" errors="0" failures="4" tests="4" '
        "time=\"0.1\">",
        '<testsuite disabled="0" errors="0" failures="4" name="suite" '
        'skipped="0" tests="4" time="0.1">',
    ]
    for name in names + ["Test A Suffix"]:
        lines.append(
            '<testcase classname="c" name="%s" time="0.01">'
            '<failure message="failure" type="failure">boom</failure>'
            "</testcase>" % name
        )
    lines += ["</testsuite>", "</testsuites>"]
    target = tmp_path / "metacharacters.xml"
    target.write_text("\n".join(lines))

    failures = [
        {
            "failed_expectation": {
                "testcase": r"\A" + re.escape(name) + r"\Z",
                "passed": True,
            },
            "actual_result": {"testcase": name, "passed": False},
        }
        for name in names
    ]

    regex_searches = []

    class ReSpy(object):
        '''Record the regular expression searches run against the report
        so the test can prove the synthetic selectors never reach the
        regex matching path.'''

        @staticmethod
        def search(pattern, name):
            regex_searches.append((pattern, name))
            return re_search(pattern, name)

    re_search = re.search
    monkeypatch.setattr(junit_ignore_failures, "re", ReSpy)

    with open(str(target), "rb") as fd:
        changed, annotated, out = junit_ignore_failures.annotate_failures(
            fd.read(), failures
        )

    # the synthetic selectors are resolved through the exact-name set:
    # no regular expression search runs against the report
    assert regex_searches == []
    assert changed is True
    # only the intended failures are annotated, never a longer name
    # sharing a prefix
    assert annotated == names
    with open(str(target), "wb") as fd:
        fd.write(out.encode("utf-8"))
    properties = read_properties(str(target))
    for name in names:
        assert properties[name]["ignored"] == "true"
    assert properties["Test A Suffix"] == {}


def test_write_preserves_file_mode(junit_file, monkeypatch, tmp_path):
    os.chmod(junit_file, 0o644)
    results = run_module({"path": junit_file, "failures": [FAILURE]}, monkeypatch, tmp_path)
    assert results["changed"] is True
    assert results["annotated"] == ["test_failing"]
    # re-read the file to prove the ignored property was actually written
    properties = read_properties(junit_file)
    assert properties["test_failing"]["ignored"] == "true"
    assert (os.stat(junit_file).st_mode & 0o777) == 0o644


def test_write_preserves_setgid_bit(junit_file, monkeypatch, tmp_path):
    # the original mode is restored after the ownership change and the
    # write: fchown can clear the setgid bit, so the mode is reapplied
    # just before the rename
    os.chmod(junit_file, 0o2755)
    results = run_module({"path": junit_file, "failures": [FAILURE]}, monkeypatch, tmp_path)
    assert results["changed"] is True
    assert (os.stat(junit_file).st_mode & 0o7777) == 0o2755
