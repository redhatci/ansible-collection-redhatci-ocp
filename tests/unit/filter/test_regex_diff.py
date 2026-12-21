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
            "failed_expectation": {"testcase": "test_other", "passed": True},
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
    assert result[0]["failed_expectation"]["testcase"] == "test_failing"
