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
import os

import pytest

from ansible_collections.redhatci.ocp.plugins.filter import junit2dict


@pytest.fixture
def junit_file(tmp_path):
    source = os.path.join(
        os.path.dirname(__file__), "..", "data", "test_junit2dict_input.xml"
    )
    target = tmp_path / "junit.xml"
    with open(source, "r") as fd:
        target.write_text(fd.read())
    return str(target)


def test_junit2dict_ignored_key(junit_file):
    filter = junit2dict.FilterModule()
    actual = filter.filters()["junit2dict"](junit_file)
    assert actual == [
        {"testcase": "test_passing", "passed": True, "ignored": False},
        {"testcase": "test_failing", "passed": False, "ignored": False},
        # 'True' is matched case-insensitively
        {"testcase": "test_ignored_failing", "passed": False, "ignored": True},
        # an 'ignored' property with another value is not ignored
        {
            "testcase": "test_ignored_other_property",
            "passed": False,
            "ignored": False,
        },
    ]


def test_junit2dict_failure_preserved(junit_file):
    from junitparser import JUnitXml

    filter = junit2dict.FilterModule()
    filter.filters()["junit2dict"](junit_file)

    xml = JUnitXml.fromfile(junit_file)
    for suite in xml:
        for case in suite:
            if case.name == "test_failing":
                assert not case.is_passed
                assert not case.is_skipped
