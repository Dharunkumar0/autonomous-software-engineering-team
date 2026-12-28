import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from repo_mode import dashboard as repo_dashboard

class RepositoryDashboardTests(unittest.TestCase):
    def test_repository_page_and_guard(self):
        at=AppTest.from_file("team_app.py",default_timeout=40).run()
        next(r for r in at.radio if r.label=="Workspace").set_value("Repository repair").run()
        self.assertFalse(at.exception)
        self.assertEqual(next(r for r in at.radio if r.label=="Agent workflow").value,"Iterative developer baseline")
        self.assertTrue(next(b for b in at.button if b.label=="Run repository workflow").disabled)
        next(b for b in at.button if b.label=="Inspect committed files").click().run()
        self.assertFalse(at.exception)
        next(c for c in at.checkbox if "authorize" in c.label).check().run()
        self.assertFalse(next(b for b in at.button if b.label=="Run repository workflow").disabled)
        self.assertFalse(at.exception)

if __name__=="__main__":unittest.main()
