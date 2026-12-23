import app
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys
from contextlib import closing
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class FocusFlowTests(unittest.TestCase):
    def test_samples(self):
        for name in ['01_sprint_planning.txt', '02_study_group.txt', '03_side_project.txt']:
            with self.subTest(name=name):
                text = (Path(__file__).resolve(
                ).parents[1]/'samples'/name).read_text()
                result = app.fallback(text)
                self.assertTrue(result['summary'])
                self.assertGreaterEqual(len(result['tasks']), 2)

    def test_missing_owner_and_date(self):
        result = app.fallback('Action: Review the release notes.')
        self.assertIsNone(result['tasks'][0]['owner'])
        self.assertIsNone(result['tasks'][0]['due_date'])

    def test_invalid_date(self):
        self.assertIsNone(app.valid_task(
            {'title': 'Test', 'due_date': '2026-02-31'})[2])

    def test_database(self):
        with tempfile.TemporaryDirectory() as d:
            with patch.object(app, 'DB', Path(d) / 'test.db'):
                app.init()

            with closing(app.connect()) as conn:
                with conn:

                    # Insert a test note
                    cursor = conn.execute(
                        """
                        INSERT INTO notes
                        (title, body, summary, mode, created_at)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        ('Test Note', 'Test Body',
                         'Test Summary', 'offline', 'now')
                    )

                    note_id = cursor.lastrowid

                    # Insert a test task
                    cursor = conn.execute(
                        """
                        INSERT INTO tasks (note_id, title)
                        VALUES (?, ?)
                        """,
                        (note_id, 'Complete testing')
                    )

                    task_id = cursor.lastrowid

                    # Update task status
                    conn.execute(
                        """
                        UPDATE tasks
                        SET status = ?
                        WHERE id = ?
                        """,
                        ('done', task_id)
                    )

                    # Verify the updated task
                    result = conn.execute(
                        """
                        SELECT status
                        FROM tasks
                        WHERE id = ?
                        """,
                        (task_id,)
                    ).fetchone()

                    self.assertIsNotNone(result)
                    self.assertEqual(result['status'], 'done')


if __name__ == '__main__':
    unittest.main()
