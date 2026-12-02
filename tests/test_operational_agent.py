import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from experiments import run_operational_agent as runner


class RunnerTests(unittest.TestCase):
    def test_dry_run_never_launches(self):
        with patch('sys.argv', ['runner', '--task', 'research/operational/O1_HTTP_OBSERVER.md']), \
                patch.object(runner.shutil, 'which', return_value='opencode'), \
                patch.object(runner.subprocess, 'Popen') as launch, \
                contextlib.redirect_stdout(io.StringIO()) as output:
            runner.main()
        self.assertFalse(json.loads(output.getvalue())['executed'])
        launch.assert_not_called()

    def test_task_escape_rejected(self):
        with patch('sys.argv', ['runner', '--task', 'AGENTS.md']), self.assertRaises(ValueError):
            runner.main()

    def test_execution_archives_and_does_not_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tasks = root / 'research' / 'operational'
            tasks.mkdir(parents=True)
            (tasks / 'START_HERE.md').write_text('rules')
            (tasks / 'task.md').write_text('task')
            with patch.object(runner, 'ROOT', root), \
                    patch('sys.argv', ['runner', '--task', 'research/operational/task.md', '--execute']), \
                    patch.object(runner.shutil, 'which', return_value='opencode'), \
                    patch.object(runner.subprocess, 'run'), \
                    patch.object(runner.subprocess, 'check_output', return_value='base\n'), \
                    patch.object(runner.subprocess, 'Popen') as launch, \
                    contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as stopped:
                launch.return_value.wait.return_value = 7
                runner.main()
            self.assertEqual(stopped.exception.code, 7)
            launch.assert_called_once()
            manifest = next((root / 'results').rglob('manifest.json'))
            record = json.loads(manifest.read_text())
            self.assertEqual(record['exit_code'], 7)
            self.assertIn('source-before.json', record['artifact_sha256'])
            self.assertIn('task.md', record['artifact_sha256'])


if __name__ == '__main__':
    unittest.main()
