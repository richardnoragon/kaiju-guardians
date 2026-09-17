"""Regression checks for Companion parsing, dispatch, and transactional writes."""
import contextlib
import importlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
coverage = importlib.import_module('check-coverage')
writer = importlib.import_module('write-context')
register = importlib.import_module('register-capability')
relocate = importlib.import_module('relocate-capability')
derive = importlib.import_module('derive-from-files')
import capture
import doctor_chat
import run_trace
import spec_context


class CompanionRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.feature = self.root / 'specs' / '001-example'
        self.feature.mkdir(parents=True)

    def invoke(self, *args):
        with patch.object(sys, 'argv', ['write-context', '--feature-dir', str(self.feature), *args]), \
                patch.object(writer, '_repo_root', return_value=self.root), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return writer._main()

    def context(self):
        return json.loads((self.feature / '.spec-context.json').read_text())

    def test_requirements_grouping_and_deduplication(self):
        text = '### Group\n- FR001 first\n#### NFR02 second\n### Requirement: **Login**  \n#### Scenario: good\n### Login\n'
        self.assertEqual(coverage.spec_requirements(text), ['FR-1', 'NFR-2', 'Login'])

    def test_coverage_excludes_ids_inside_test_paths(self):
        result = coverage.coverage_map('| FR001 | tests/fr-2/foo.py |\n| Login | src/login.test.ts |', ['Login'])
        self.assertEqual(result, {'FR-1': ['tests/fr-2/foo.py'], 'login': ['src/login.test.ts']})
        self.assertEqual(coverage.spec_requirements('### Login' + ' ' * 100000), ['Login'])
        self.assertEqual(coverage.TEST_TOKEN.findall('src/tests/foo.py'), ['tests/foo.py'])

    def test_additive_capture_precedes_lifecycle(self):
        self.assertEqual(self.invoke('--decision', 'Use JSON', '--verified', 'Tests pass', '--finish'), 0)
        ctx = self.context()
        self.assertEqual(ctx['decisions'][0]['decision'], 'Use JSON')
        self.assertEqual(ctx['verified'][0]['what'], 'Tests pass')
        self.assertNotIn('history', ctx)

    def test_invalid_batch_validated_before_any_write(self):
        self.assertEqual(self.invoke('--decision', 'Do not write', '--batch', '{"coverage":[{"req":"FR-1","tests":1}]}'), 2)
        self.assertFalse((self.feature / '.spec-context.json').exists())

    def test_batch_validation(self):
        for item in [None, {}, {'req': ''}, {'req': 'FR-1', 'title': 1}, {'req': 'FR-1', 'tasks': 1}]:
            with self.subTest(item=item), self.assertRaises(ValueError):
                capture._parsed_batch(json.dumps({'coverage': [item]}))

    def test_mismatched_tasks_directory_does_not_write(self):
        self.assertEqual(self.invoke('--tasks-file', str(self.root / 'other/tasks.md')), 0)
        self.assertIn('disagree', writer._OUTCOME['reason'])
        self.assertFalse((self.feature / '.spec-context.json').exists())

    def test_lifecycle_and_task_dispatch(self):
        self.assertEqual(self.invoke('--step', 'implement', '--status', 'implementing'), 0)
        self.assertEqual(self.invoke('--task', 'T001', '--did', ' done ', '--files', 'a.py, b.py'), 0)
        ctx = self.context()
        self.assertEqual(ctx['task_summaries']['T001']['did'], 'done')
        self.assertEqual(ctx['task_summaries']['T001']['files'], ['a.py', 'b.py'])

    def test_feature_pointer_precedence(self):
        (self.root / '.specify').mkdir()
        (self.root / '.specify/feature.json').write_text(json.dumps({'FEATURE_DIR': 'specs/001-example'}))
        with patch.dict('os.environ', {}, clear=True):
            self.assertEqual(spec_context.resolve_feature_dir(self.root, None), self.feature)
            self.assertEqual(spec_context.resolve_feature_dir(self.root, 'override'), self.root / 'override')

    def test_atomic_write_failure_preserves_context_and_cleans_temp(self):
        target = self.feature / '.spec-context.json'
        target.write_text('{"old":true}')
        with patch.object(spec_context.os, 'replace', side_effect=OSError('failed')), self.assertRaises(OSError):
            spec_context.atomic_write(target, {'new': True})
        self.assertEqual(json.loads(target.read_text()), {'old': True})
        self.assertEqual(list(self.feature.glob('*.tmp')), [])
        self.assertEqual(spec_context._CTX_LOCKS, {})

    def test_relocation_rolls_back_failed_registry_write(self):
        register.register(str(self.root), 'example', ['src/example/**'], [], None)
        source = self.root / register._default_spec('example')
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text('# Example')
        before = (self.root / register.CONFIG_REL).read_text()
        with patch.object(relocate, '_write_config', side_effect=OSError('failed')), self.assertRaises(relocate.RolledBackError):
            relocate.relocate(str(self.root), 'colocated', name='example')
        self.assertEqual(source.read_text(), '# Example')
        self.assertFalse((self.root / 'src/example/example.spec.md').exists())
        self.assertEqual((self.root / register.CONFIG_REL).read_text(), before)

    def test_trace_malformed_records(self):
        path = run_trace.trace_path(self.feature)
        path.write_text('\nno json\n[]\n{"truncated":"bad"}\n{"truncated":2}\n{"op":"capture"}\n{"verdict":"ok"}\n{}\n')
        result = run_trace.read(self.feature)
        self.assertEqual((result.unparseable, result.truncated), (4, 2))
        self.assertEqual(len(result.events), 1)
        self.assertEqual(len(result.verdicts), 1)

    def test_chat_counts_retries_and_explicit_failures(self):
        call = {'type': 'assistant', 'message': {'content': [{'type': 'tool_use', 'input': {'command': 'test', 'file_path': 'a.py'}}]}}
        entries = [call, call, call, {'type': 'user', 'message': {'content': [{'type': 'tool_result', 'is_error': True}]}}]
        stats = doctor_chat.analyze(entries)
        self.assertEqual((stats['tool_calls'], stats['retries'], stats['failures']), (3, 2, 1))
        self.assertEqual(stats['churn'], {'a.py': 3})

    def test_derive_completed_tasks_is_idempotent(self):
        (self.feature / 'tasks.md').write_text('- [x] T001 Done\n- [x] T002 Also done\n')
        with contextlib.redirect_stderr(io.StringIO()):
            derive.derive(self.feature)
            before = self.context()
            derive.derive(self.feature)
        self.assertEqual(self.context(), before)
        self.assertEqual(before['status'], 'implemented')
        self.assertEqual(before['currentTask'], 'T002')


if __name__ == '__main__':
    unittest.main()
