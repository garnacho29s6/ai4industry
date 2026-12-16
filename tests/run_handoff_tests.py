"""Run original reviewed tests against production data (test code never shipped)."""
import sys,unittest
from fullbook import bridge
sys.path.insert(0,str(bridge.BASE))
import fullbook_test_coverage as c, fullbook_test_api as a, fullbook_test_reviewed as r
c.BASE=bridge.BASE;r.P=bridge.BASE
suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromModule(m) for m in (c,a,r)])
if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():raise SystemExit(1)
