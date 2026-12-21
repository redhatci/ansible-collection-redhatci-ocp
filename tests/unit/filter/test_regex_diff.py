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

from ansible_collections.redhatci.ocp.plugins.filter import regex_diff


EXPECTED = [{"testcase": "test_failing", "passed": True}, {"testcase": "test_absent", "passed": True}]


def test_mismatch_not_ignored_produces_failure():
    actual = [{"testcase": "test_failing", "passed": False, "ignored": False}]
    result = regex_diff.FilterModule().filters()["regex_diff"](EXPECTED, actual)
    assert result == [
        {
            "failed_expectation": {"testcase": "test_failing", "passed": True},
            "actual_result": {
                "testcase": "test_failing",
                "passed": False,
                "ignored": False,
            },
        },
        {"expected_testcase_absent": {"testcase": "test_absent", "passed": True}},
    ]


def test_mismatch_ignored_is_tolerated_when_not_mandatory():
    actual = [{"testcase": "test_failing", "passed": False, "ignored": True}]
    result = regex_diff.FilterModule().filters()["regex_diff"](EXPECTED, actual, False)
    assert result == [
        {"expected_testcase_absent": {"testcase": "test_absent", "passed": True}},
    ]


def test_mismatch_ignored_fails_when_mandatory():
    actual = [{"testcase": "test_failing", "passed": False, "ignored": True}]
    filters = regex_diff.FilterModule().filters()["regex_diff"]
    for result in (
        filters(EXPECTED, actual),
        filters(EXPECTED, actual, True),
    ):
        assert result == [
            {
                "failed_expectation": {"testcase": "test_failing", "passed": True},
                "actual_result": {
                    "testcase": "test_failing",
                    "passed": False,
                    "ignored": True,
                },
            },
            {"expected_testcase_absent": {"testcase": "test_absent", "passed": True}},
        ]


def test_expected_absent_still_fails_when_ignored_present():
    actual = [{"testcase": "some_other_test", "passed": True, "ignored": True}]
    result = regex_diff.FilterModule().filters()["regex_diff"](EXPECTED, actual)
    assert result == [
        {"expected_testcase_absent": {"testcase": "test_failing", "passed": True}},
        {"expected_testcase_absent": {"testcase": "test_absent", "passed": True}},
    ]


def test_matching_results_no_diff():
    expected = [{"testcase": "test_ok", "passed": True}]
    actual = [{"testcase": "test_ok", "passed": True, "ignored": False}]
    result = regex_diff.FilterModule().filters()["regex_diff"](expected, actual)
    assert result == []


def test_unmatched_failures_returns_only_unmatched_failing_testcases():
    expected = [{"testcase": "test_failing", "passed": True}]
    actual = [
        {"testcase": "test_failing", "passed": False, "ignored": False},
        {"testcase": "test_other", "passed": False, "ignored": False},
        {"testcase": "test_passing", "passed": True, "ignored": False},
    ]
    result = regex_diff.FilterModule().filters()["regex_unmatched_failures"](
        expected, actual
    )
    assert result == [
        {
            "failed_expectation": {"testcase": "^test_other$", "passed": True},
            "actual_result": {
                "testcase": "test_other",
                "passed": False,
                "ignored": False,
            },
        },
    ]


def test_unmatched_failures_expectation_expecting_failure_matches():
    expected = [{"testcase": "test_failing", "passed": False}]
    actual = [{"testcase": "test_failing", "passed": False, "ignored": False}]
    result = regex_diff.FilterModule().filters()["regex_unmatched_failures"](
        expected, actual
    )
    assert result == []


def test_unmatched_failures_empty_expectations():
    actual = [{"testcase": "test_failing", "passed": False, "ignored": False}]
    result = regex_diff.FilterModule().filters()["regex_unmatched_failures"](
        [], actual
    )
    assert len(result) == 1
    assert result[0]["failed_expectation"]["testcase"] == "^test_failing$"


def test_unmatched_failures_pattern_is_anchored():
    # the synthetic expectation must match only the exact testcase name
    actual = [
        {"testcase": "test", "passed": False, "ignored": False},
        {"testcase": "test_long", "passed": False, "ignored": False},
    ]
    result = regex_diff.FilterModule().filters()["regex_unmatched_failures"](
        [], actual
    )
    patterns = [e["failed_expectation"]["testcase"] for e in result]
    assert patterns == ["^test$", "^test_long$"]
    from re import compile

    for pattern, name in zip(patterns, ("test", "test_long")):
        # matches its own name and does not match the other testcase
        assert compile(pattern).search(name)
        assert not compile(pattern).search("test" if name != "test" else "test_long")


def test_anchored_unmatched_failure_does_not_waive_longer_testcase():
    # an unmatched failure named 'test' must not annotate 'test_long'
    actual = [{"testcase": "test", "passed": False, "ignored": False}]
    result = regex_diff.FilterModule().filters()["regex_unmatched_failures"](
        [], actual
    )
    # feeding the synthetic expectation back into regex_diff on a longer
    # testcase treats it as expected-but-absent, not as a match
    other = [{"testcase": "test_long", "passed": False, "ignored": True}]
    diff = regex_diff.FilterModule().filters()["regex_diff"](
        [result[0]["failed_expectation"]], other, False
    )
    assert diff == [
        {"expected_testcase_absent": {"testcase": "^test$", "passed": True}},
    ]


def test_annotated_failure_tolerated_in_both_modes():
    # the validate task honors run-authorized ignored annotations for
    # non-mandatory entries in normal mode (the module wrote ignored=true
    # and regex_diff suppresses the mismatch) ...
    actual = [{"testcase": "test_failing", "passed": False, "ignored": True}]
    result = regex_diff.FilterModule().filters()["regex_diff"](
        [{"testcase": "test_failing", "passed": True}], actual, False
    )
    assert result == []

    # ... and a passing testcase with an annotated name is never waived:
    # a mismatch on a passing testcase stays a failed expectation even
    # when a testcase with the same name was annotated elsewhere
    passing = [{"testcase": "test_failing", "passed": True, "ignored": False}]
    result = regex_diff.FilterModule().filters()["regex_diff"](
        [{"testcase": "test_failing", "passed": False}], passing, False
    )
    assert result == [
        {
            "failed_expectation": {"testcase": "test_failing", "passed": False},
            "actual_result": {
                "testcase": "test_failing",
                "passed": True,
                "ignored": False,
            },
        },
    ]
