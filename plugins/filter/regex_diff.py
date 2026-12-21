class FilterModule(object):
    def filters(self):
        return {
            'regex_diff': self.regex_diff,
            'regex_unmatched_failures': self.regex_unmatched_failures,
        }

    def regex_diff(self, expected, actual, mandatory=True):
        '''
        To get the difference between two lists (items in 'expected' that are not present in 'actual').
        The lists should be in the following format:
        [{'testcase': 'BlaBlaTest', 'passed': False}, {'testcase': 'Bla*', 'passed': True}].
        The 'expected' list may contain standard Python regex in the 'testcase' field.
        The optional 'mandatory' argument (default True) carries the mandatory
        status of the expectations: a status mismatch on an actual entry
        carrying an additional 'ignored' key set to True (typically produced
        by the junit2dict filter from a testcase carrying an 'ignored'
        property) is tolerated only for non-mandatory expectations, so the
        mandatory gate never delegates its decision to the report content.
        Expected-but-absent testcases always produce a difference.
        '''
        from re import compile
        failed_tests = []
        for ex_case in expected:
            absent = True
            for ac_case in actual:
                # check if the expected testcase is present in the actual results
                if compile(ex_case.get('testcase')).search(ac_case.get('testcase')):
                    absent = False
                    # if it's present but the result is not as expected
                    # (an ignored result is only tolerated by a
                    # non-mandatory expectation)
                    tolerated = not mandatory and ac_case.get('ignored')
                    if ex_case['passed'] != ac_case['passed'] and not tolerated:
                        failed_tests.append({'failed_expectation': ex_case, 'actual_result': ac_case})
            # if expected test is absent in the actual results
            if absent:
                failed_tests.append({'expected_testcase_absent': ex_case})
        return failed_tests

    def regex_unmatched_failures(self, expected, actual):
        '''
        To compute the failing testcases of 'actual' that are not matched by
        any expectation of 'expected' (same format as for regex_diff).
        The result is a list of failed_expectation entries suitable for the
        junit_ignore_failures module: every failing testcase not covered by
        an expectation gets a synthetic expectation expecting it to pass, so
        it is annotated as ignored in the JUnit file instead of remaining
        silently unverified.
        '''
        from re import compile, escape
        patterns = [compile(ex_case.get('testcase')) for ex_case in expected]
        failures = []
        for ac_case in actual:
            if ac_case.get('passed'):
                continue
            if any(p.search(ac_case.get('testcase')) for p in patterns):
                # matched by an expectation: the expectation itself decides
                continue
            failures.append({
                'failed_expectation': {
                    # Anchor the synthetic pattern so it matches only the
                    # exact testcase name and not longer names sharing a
                    # prefix or suffix (for example 'test' would also
                    # match 'test_long').
                    'testcase': '^' + escape(ac_case['testcase']) + '$',
                    'passed': True,
                },
                'actual_result': ac_case,
            })
        return failures
