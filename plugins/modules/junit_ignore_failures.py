#!/usr/bin/python
# -*- coding: utf-8 -*-

# Copyright (C) 2026 Red Hat, Inc.
#
# Licensed under the Apache License, Version 2.0 (the "License"); you may
# not use this file except in compliance with the License. You may obtain
# a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
# License for the specific language governing permissions and limitations
# under the License.

from __future__ import absolute_import, division, print_function

__metaclass__ = type

DOCUMENTATION = r"""
---
module: junit_ignore_failures

short_description: Mark failing JUnit testcases as ignored

version_added: "7.1.0"

description:
    - Annotate failing testcases of a JUnit XML file by adding a testcase
      level C(<properties>) child with a property named C(ignored) set to the
      string C(true) and, optionally, a property named C(ticket) carrying a
      tracking ticket.
    - The list of failures is the output of the
      L(regex_diff filter,https://github.com/redhatci/ansible-collection-redhatci-ocp/blob/main/plugins/filter/regex_diff.py);
      only entries carrying a C(failed_expectation) are processed, as entries
      with C(expected_testcase_absent) have no testcase element to annotate.
    - The module never rewrites or removes C(<failure>), C(<error>) or
      C(<skipped>) elements, never modifies testcase attributes or testsuite
      counts, and is idempotent (an already annotated file is left untouched).
    - Testcases already carrying an C(ignored) property set to C(true) are
      left untouched so an existing waiver is never overwritten.
    - The report is written atomically (temporary file in the same
      directory renamed over the original) so the original file is
      preserved when the write fails.

options:
    path:
        description:
            - Path of the JUnit XML file to annotate in place.
        required: true
        type: path
    failures:
        description:
            - The list of failed expectations as produced by the
              C(regex_diff) filter.
            - Only entries carrying a C(failed_expectation) with a
              C(testcase) regular expression and a C(passed) boolean are
              processed.
            - Entries generated for a single testcase (by the
              C(regex_unmatched_failures) filter or the verify_tests
              role) also carry the literal testcase name in
              C(actual_result.testcase) next to the
              C(\A...\Z)-anchored C(failed_expectation.testcase)
              pattern; such selectors are matched by exact name instead
              of a regular expression search, while configured patterns
              keep full regular expression semantics.
        required: true
        type: list
        elements: dict
    ticket:
        description:
            - Optional tracking ticket stored as a C(ticket) property on
              every annotated testcase.
        required: false
        type: str

author:
    - Coding Agent (@dcibot)
"""

EXAMPLES = r"""
- name: Mark tolerated failures as ignored
  redhatci.ocp.junit_ignore_failures:
    path: "{{ item }}"
    failures: "{{ vt_expectation_failed }}"
    ticket: "{{ t.ticket | default(omit) }}"
"""

RETURN = r"""
changed:
    description: True when the JUnit XML file has been modified.
    type: bool
    returned: always
annotated:
    description: Names of the testcases that have been annotated.
    type: list
    elements: str
    returned: always
"""

import os
import re
import tempfile

from ansible.module_utils.basic import AnsibleModule

try:
    from junitparser import JUnitXml, Properties, Property

    HAS_JUNITPARSER = True
    JUNITPARSER_ERROR = None
except ImportError:
    HAS_JUNITPARSER = False
    JUNITPARSER_ERROR = None


def _get_properties(case):
    '''Return the <properties> child of a testcase, creating it when absent.

    The element is attached to the testcase element so callers can mutate it
    in place.
    '''
    properties = case.child(Properties)
    if properties is None:
        properties = Properties()
        case.append(properties)
    return properties


def _set_property(properties, name, value):
    '''Add or update a property named C(name) with C(value).

    Return True when the property was added or its value changed.
    '''
    for prop in properties:
        if prop.name == name:
            if prop.value == value:
                return False
            prop.value = value
            return True
    properties.add_property(Property(name, value))
    return True


def _is_ignored(case):
    '''Return True when the testcase carries a property named "ignored"
    with the value "true" (case-insensitive), mirroring the junit2dict
    filter.'''
    properties = case.child(Properties)
    if properties is None:
        return False
    for prop in properties:
        if prop.name == "ignored" and str(prop.value).lower() == "true":
            return True
    return False


def _deduplicated_expectations(failures):
    '''Return the failed expectations deduplicated by testcase selector
    and expected status, preserving the original order.

    Each item is a tuple with the failed expectation and the literal
    testcase name the entry was produced from (the C(actual_result)
    testcase of the entry), or None when the entry carries no literal
    name. The producers of synthetic per-testcase selectors (the
    regex_unmatched_failures filter and the verify_tests role) always
    carry the literal name alongside the anchored pattern.'''
    seen = set()
    expectations = []
    for entry in failures:
        if "failed_expectation" not in entry:
            continue
        ex_case = entry["failed_expectation"]
        literal = None
        actual = entry.get("actual_result")
        if isinstance(actual, dict):
            literal = actual.get("testcase")
        key = (ex_case.get("testcase", ""), ex_case.get("passed"), literal)
        if key in seen:
            continue
        seen.add(key)
        expectations.append((ex_case, literal))
    return expectations


def annotate_failures(xml_text, failures, ticket=None):
    '''Annotate the failing testcases of a JUnit XML document.

    Takes the JUnit XML content as bytes (so the XML parser honors the
    encoding declaration; a str input is rejected), the failures as
    produced by the regex_diff filter and an optional ticket. Returns a
    tuple with the changed flag, the list of annotated testcase names and
    the resulting XML text.
    '''
    if not HAS_JUNITPARSER:
        raise Exception(JUNITPARSER_ERROR)

    if isinstance(xml_text, str):
        raise TypeError(
            "annotate_failures expects the JUnit XML content as bytes"
        )

    xml = JUnitXml.fromstring(xml_text)

    # A wildcard pattern matching several testcases yields one
    # failed_expectation per testcase from the regex_diff filter; scan each
    # expectation only once.
    failed_expectations = _deduplicated_expectations(failures)

    # Synthetic literal-name selectors are matched through a set while
    # regex matching is reserved for the configured patterns: reports
    # with thousands of testcases are not scanned against thousands of
    # synthetic patterns. A synthetic selector is an anchored pattern
    # (\A...\Z, as produced by the regex_unmatched_failures filter
    # and the verify_tests role) whose entry carries the literal
    # testcase name it was generated from; the name is taken directly
    # from the entry instead of being reconstructed by unescaping the
    # pattern, so testcase names containing regular expression
    # metacharacters (spaces, brackets, hyphens) stay on the fast path.
    # Only the \A and \Z anchors mark a selector as synthetic: a
    # configured pattern such as ^TestCase$ keeps its regular
    # expression semantics (Python $ also matches before a trailing
    # newline) on the regex matching path. As a failing testcase is
    # annotated when a matching expectation disagrees with its status,
    # only the expectations expecting a pass are kept for the exact
    # names.
    exact_names = set()
    regex_expectations = []
    for ex_case, literal in failed_expectations:
        pattern = ex_case.get("testcase", "")
        if (
            isinstance(literal, str)
            and len(pattern) >= 4
            and pattern.startswith(r"\A")
            and pattern.endswith(r"\Z")
        ):
            if ex_case.get("passed") is not False:
                exact_names.add(literal)
        else:
            regex_expectations.append(ex_case)

    changed = False
    annotated_names = []
    annotated_seen = set()
    for suite in xml:
        for case in suite:
            if _is_ignored(case):
                # Never rewrite an existing waiver (for example one
                # annotated by an earlier entry), mirroring analyse-job's
                # is_ignored() semantics.
                continue
            # Skipped testcases are treated as passed, mirroring the
            # junit2dict filter.
            passed = case.is_passed or case.is_skipped
            if passed:
                # Only failing testcases are annotated; a passing
                # testcase never carries a failure waiver.
                continue
            name = str(case.name)
            annotate = name in exact_names
            if not annotate:
                for ex_case in regex_expectations:
                    if not re.search(ex_case.get("testcase", ""), name):
                        continue
                    if ex_case.get("passed") != passed:
                        annotate = True
                        break
            if not annotate:
                continue
            properties = _get_properties(case)
            case_changed = _set_property(properties, "ignored", "true")
            if ticket is not None:
                case_changed = _set_property(
                    properties, "ticket", str(ticket)
                ) or case_changed
            if case_changed and name not in annotated_seen:
                annotated_seen.add(name)
                annotated_names.append(name)
            changed = changed or case_changed

    xml_text_out = xml.tostring()
    if isinstance(xml_text_out, bytes):
        xml_text_out = xml_text_out.decode("utf-8")

    return changed, annotated_names, xml_text_out


def _atomic_write(path, xml_text_out):
    '''Write the XML text to C(path) atomically.

    The content is first written to a temporary file in the same directory
    and only renamed over the original path once the write succeeded, so a
    mid-write failure preserves the original report. The temporary file is
    removed on failure.
    '''
    # tempfile.mkstemp creates the file with mode 0600; restore the
    # original file's mode and ownership before the rename so the report
    # keeps its permissions.
    stat = os.stat(path)
    tmp_fd, tmp_path = tempfile.mkstemp(
        dir=os.path.dirname(path) or ".",
        prefix=os.path.basename(path) + ".",
        suffix=".tmp",
    )
    try:
        if os.geteuid() == 0:
            try:
                os.fchown(tmp_fd, stat.st_uid, stat.st_gid)
            except OSError:
                pass
        else:
            # Not running as root: try to preserve the group ownership so
            # group-read access survives the atomic replace when the
            # writer is a member of the file's group.
            try:
                os.fchown(tmp_fd, -1, stat.st_gid)
            except OSError:
                pass
        with os.fdopen(tmp_fd, "wb") as fd:
            fd.write(xml_text_out.encode("utf-8"))
        # Restore the mode AFTER the ownership change and the write:
        # fchown can clear the setuid and setgid bits, so the mode is
        # reapplied just before the rename.
        os.chmod(tmp_path, stat.st_mode)
        os.replace(tmp_path, path)
    except Exception:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


def run_module():
    module_args = dict(
        path=dict(type="path", required=True),
        failures=dict(type="list", elements="dict", required=True),
        ticket=dict(type="str", required=False, default=None),
    )

    result = dict(
        changed=False,
        annotated=[],
    )

    module = AnsibleModule(
        argument_spec=module_args,
        supports_check_mode=True,
    )

    if not HAS_JUNITPARSER:
        module.fail_json(
            msg="junitparser is required for this module",
            exception=JUNITPARSER_ERROR,
        )

    path = module.params["path"]
    failures = module.params["failures"]
    ticket = module.params["ticket"]

    try:
        # Read the report as bytes so the XML parser honors the encoding
        # declared in the document instead of forcing UTF-8.
        with open(path, "rb") as fd:
            xml_text = fd.read()
        changed, annotated_names, xml_text_out = annotate_failures(
            xml_text, failures, ticket
        )
    except Exception as e:  # pylint: disable=broad-except
        module.fail_json(
            msg="Failed to annotate failures in %s: %s" % (path, str(e)), **result
        )

    result["changed"] = changed
    result["annotated"] = annotated_names

    if changed and not module.check_mode:
        try:
            _atomic_write(path, xml_text_out)
        except Exception as e:  # pylint: disable=broad-except
            module.fail_json(
                msg="Failed to write %s: %s" % (path, str(e)), **result
            )

    module.exit_json(**result)


def main():
    run_module()


if __name__ == "__main__":
    main()
