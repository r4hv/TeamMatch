import unittest
from types import SimpleNamespace
from matching import build_features

class MatchingTests(unittest.TestCase):
    def test_skill_gap_is_detected(self):
        user = SimpleNamespace(skills="Python, AI", interests="AI")
        member = SimpleNamespace(skills="Backend")
        team = SimpleNamespace(
            members=[member], required_skills="Python, AI, Backend",
            project_idea="AI education", spots_left=2
        )
        result = build_features(user, team)
        self.assertEqual(result["skill_match"], 1)
        self.assertEqual(result["has_open_slot"], 1)

if __name__ == "__main__":
    unittest.main()
