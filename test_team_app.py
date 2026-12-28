import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
import agent_team
from test_team import Fake,plan,qa,dev,review,UNIQUE

class DashboardTests(unittest.TestCase):
    def test_dashboard_run_and_history(self):
        app=agent_team.ROOT/"team_app.py";actual=agent_team.research
        def fixture(ticket,**kwargs):return actual(ticket,llm=Fake([plan(),qa([[9,9,2]],[9,2]),dev(UNIQUE),review()]),**kwargs)
        with tempfile.TemporaryDirectory() as tmp,patch.object(agent_team,"RUNS",Path(tmp)),patch.object(agent_team,"research",side_effect=fixture):
            # The default research output root is defined at import time, so direct
            # this test's fixture to temporary storage explicitly.
            def isolated(ticket,**kwargs):return actual(ticket,llm=Fake([plan(),qa([[9,9,2]],[9,2]),dev(UNIQUE),review()]),root=Path(tmp),**kwargs)
            with patch.object(agent_team,"research",side_effect=isolated):
                at=AppTest.from_file(str(app),default_timeout=30).run()
                self.assertFalse(at.exception)
                next(b for b in at.button if b.label=="Run selected workflow").click().run()
                self.assertFalse(at.exception)
                self.assertTrue(any(m.label=="Held-out" for m in at.metric))
                next(r for r in at.radio if r.label=="Workspace").set_value("Run history").run()
                self.assertFalse(at.exception);self.assertTrue(any(m.label=="Held-out" for m in at.metric))
if __name__=="__main__":unittest.main()

