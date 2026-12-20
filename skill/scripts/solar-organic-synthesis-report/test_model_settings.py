"""Tests for the source-derived model-setting table."""
import unittest

from model_settings import REPOS, model_rows, model_sources, execution_origin


class ModelSettingsTest(unittest.TestCase):
    def test_six_model_rows_are_grounded_and_compact(self):
        rows = model_rows()
        self.assertEqual(rows[0], ["역할","모델","저장소","버전·설정","기존 실행 기록"])
        self.assertEqual([row[1] for row in rows[1:]], list(REPOS))
        self.assertEqual(len(rows), 7)
        self.assertTrue(all(len(row) == 5 for row in rows))
        self.assertTrue(all("http" not in cell for row in rows for cell in row))
        self.assertIn("수율 % 아님", rows[5][4])
        self.assertIn("MAE 20.51%p", rows[6][4])
        self.assertIn("ZINC 재고", rows[1][3])

    def test_synthesis_runs_are_distinct_from_author_and_review(self):
        origin = execution_origin()
        self.assertEqual(origin['current_run']['model'], 'solar-mini-4-5-261203')
        self.assertEqual(origin['current_run']['reasoning_effort'], 'max')
        self.assertEqual(origin['reused']['models'], list(REPOS))
        attempts = origin['prior_followup']['synthex_attempts']
        self.assertTrue(any(x['status']=='failed' for x in attempts))
        self.assertTrue(any(x['status']=='complete' and 'Empty steps' in x['note'] for x in attempts))
        self.assertIn('third strategy timed out', attempts[-1]['note'])
        self.assertEqual(origin['reused']['sources_by_model'],model_sources())
        strategies=origin['prior_followup']['synthex_strategies']
        self.assertEqual([r['matched_forward_ids'] for r in strategies],[[None],['S1','S2'],[]])
        self.assertEqual(strategies[2]['failure'],'TimeoutError')
        self.assertIn('동일 검증셋', origin['prior_followup']['scope'])
        self.assertIn('Pro 4',origin['harness']['scope'])

    def test_sources_are_relative_existing_files(self):
        sources = model_sources()
        self.assertEqual(set(sources), set(REPOS))
        self.assertTrue(all(not name.startswith(("/", "\\"))
                            for names in sources.values() for name in names))
        self.assertIn("inputs/conditions/provenance.json", sources["ASKCOS"])
        self.assertIn("inputs/drfp_yield/metrics.json", sources["DRFP"])


if __name__ == "__main__":
    unittest.main()
