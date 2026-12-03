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
"""
Rule forbidding ``ignore_errors`` on every task
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from ansiblelint.rules import AnsibleLintRule

if TYPE_CHECKING:
    from ansiblelint.file_utils import Lintable
    from ansiblelint.utils import Task


class NoIgnoreErrorsRule(AnsibleLintRule):
    """Forbid ``ignore_errors`` on every task, registered ones included.

    The stock ``ignore-errors`` rule deliberately skips tasks that register
    their result, which lets ``ignore_errors: true`` slip through on retry or
    polling tasks.  This rule has no such exemption: errors must be handled
    with an explicit ``failed_when`` condition (or ``block``/``rescue``).
    """

    id = "redhat-ci-no-ignore-errors"
    description = (
        "Do not use ``ignore_errors``, not even on tasks that register their "
        "result: use ``failed_when`` or ``block``/``rescue`` instead."
    )
    severity = "MEDIUM"
    tags = ["unpredictability", "redhat"]
    needs_raw_task = True

    def matchtask(
        self,
        task: Task,
        file: Lintable | None = None,
    ) -> bool:
        """Return True when the task (or its raw form) ignores errors."""
        raw_task = task.get("__raw_task__") or {}
        return bool(task.get("ignore_errors") or raw_task.get("ignore_errors"))


if "pytest" in sys.modules:
    import pytest

    if TYPE_CHECKING:
        from ansiblelint.testing import RunFromText

    IGNORE_ERRORS_REGISTER = """
- hosts: all
  tasks:
    - name: Run a command and ignore its errors
      ansible.builtin.command: /bin/true
      register: cmd_result
      until: cmd_result.rc == 0
      retries: 3
      ignore_errors: true
"""

    FAILED_WHEN_FALSE = """
- hosts: all
  tasks:
    - name: Run a command and inspect its result
      ansible.builtin.command: /bin/true
      register: cmd_result
      until: cmd_result.rc == 0
      retries: 3
      failed_when: false
"""

    @pytest.mark.parametrize(
        "rule_runner",
        (NoIgnoreErrorsRule,),
        indirect=["rule_runner"],
    )
    def test_ignore_errors_register(rule_runner: RunFromText) -> None:
        """A registered task using ignore_errors is reported."""
        assert len(rule_runner.run_playbook(IGNORE_ERRORS_REGISTER)) == 1

    @pytest.mark.parametrize(
        "rule_runner",
        (NoIgnoreErrorsRule,),
        indirect=["rule_runner"],
    )
    def test_failed_when_false(rule_runner: RunFromText) -> None:
        """A task using failed_when: false is not reported."""
        assert len(rule_runner.run_playbook(FAILED_WHEN_FALSE)) == 0
