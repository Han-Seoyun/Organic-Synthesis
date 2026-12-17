"""Offline behavior checks; synthetic figures are not course evidence."""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from build_instructions import build_bundle, PROFILES
from plot_style import export_figure, report_style, select_report_font

SKILLS = Path(__file__).resolve().parents[2]


class InheritanceTests(unittest.TestCase):
    def test_each_course_receives_shared_rules_and_only_its_profile(self):
        for course, (profile, _) in PROFILES.items():
            with self.subTest(course=course):
                result = build_bundle(course)
                self.assertIn('references/solar-report/references/scientific-writing.md', result['instruction_files'])
                self.assertIn('references/solar-report/references/visualization.md', result['instruction_files'])
                foreign = {name for name, _ in PROFILES.values()} - {profile}
                self.assertFalse(any(path.startswith(tuple(foreign)) for path in result['instruction_files']))
                for path, digest in result['hashes'].items():
                    raw=(SKILLS / path).read_bytes()
                    if path=='SKILL.md': raw=raw.replace(b'\r\n',b'\n')
                    self.assertEqual(hashlib.sha256(raw).hexdigest(), digest)

    def test_shared_change_is_inherited_without_copying_course_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ('references', 'assets', 'scripts'):
                shutil.copytree(SKILLS/name, root/name)
            shutil.copy2(SKILLS/'SKILL.md', root/'SKILL.md')
            before = {course: build_bundle(course, skills_root=root) for course in PROFILES}
            shared = root / 'references/solar-report/references/scientific-writing.md'
            shared.write_text(shared.read_text(encoding='utf-8') + '\nSYNTHETIC INHERITANCE MARKER\n', encoding='utf-8')
            for course in PROFILES:
                after = build_bundle(course, skills_root=root)
                self.assertIn('SYNTHETIC INHERITANCE MARKER', after['instructions'])
                key = 'references/solar-report/references/scientific-writing.md'
                self.assertNotEqual(before[course]['hashes'][key], after['hashes'][key])

    def test_standalone_course(self):
        self.assertEqual(set(PROFILES), {'organic-synthesis'})
        for other in ('data-mining','deep-learning'):
            with self.assertRaisesRegex(ValueError,'Unknown course'):
                build_bundle(other)

    def test_submission_bundle_matches_local_sources(self):
        result=build_bundle('organic-synthesis')
        saved=json.loads((SKILLS/'references/lidocaine/solar-bundle-live.json').read_text('utf-8-sig'))
        self.assertEqual(result['hashes'],saved['hashes'])
        self.assertEqual(result['instructions'],saved['instructions'])
        for name in result['hashes']:
            self.assertIn(Path(name).parts[0], {'scripts','assets','references','SKILL.md'})
            self.assertTrue((SKILLS/name).resolve().is_relative_to(SKILLS.resolve()))


class PromptEntryTests(unittest.TestCase):
    def setUp(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location("lidocaine_entry",SKILLS/"scripts/reproduce.py")
        self.entry=importlib.util.module_from_spec(spec)
        with patch('subprocess.run') as launch:
            spec.loader.exec_module(self.entry)
            launch.assert_not_called()

    def test_missing_credentials_never_start_generation(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(self.entry,'ROOT',Path(tmp)), \
                patch.dict('os.environ',UPSTAGE_API_KEY=''), patch.object(self.entry,'run') as run, \
                patch('sys.stdout'):
            with self.assertRaises(SystemExit):
                self.entry.generate()
            run.assert_not_called()
            self.assertEqual(len(list((Path(tmp)/'report').glob('*_미승인.docx'))),1)

    def test_entry_paths_are_anchored_to_the_cloned_repository(self):
        expected = SKILLS.resolve()
        self.assertEqual(self.entry.SKILL.resolve(), expected)
        self.assertEqual(self.entry.ROOT.resolve(), expected.parent)
        self.assertEqual(
            self.entry.SCRIPTS.resolve(),
            (expected / 'scripts/solar-organic-synthesis-report').resolve(),
        )

    def test_resume_uses_existing_results_without_new_folder(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict('os.environ',UPSTAGE_API_KEY='mock'), \
                patch.object(self.entry,'ROOT',Path(tmp)), patch.object(self.entry,'check'), \
                patch.object(self.entry,'run') as run, patch('sys.stdout'):
            target=Path(tmp)/'results/lidocaine/reproduction-test'
            attempt=target/'attempts/manuscript-1'
            attempt.mkdir(parents=True)
            for name in ('sources','evidence','labels4','figures.sha256'):
                (target/(name+'.json')).touch()
            for name in ('rejection','manuscript','manuscript.request','manuscript.response'):
                (attempt/(name+'.json')).touch()
            with self.assertRaisesRegex(SystemExit,'Layout review failed'):
                self.entry.generate(resume=target)
            self.assertEqual(run.call_args_list[0].args[1:],(target.resolve(),'manuscript','--resume'))
            self.assertEqual(list(target.parent.iterdir()),[target])
            self.assertEqual(len(list((Path(tmp)/'report').glob('*_미승인.docx'))),1)

    def test_agent_entry_returns_new_file_only_after_publication(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict('os.environ',UPSTAGE_API_KEY='mock'), \
                patch.object(self.entry,'ROOT',Path(tmp)), patch.object(self.entry,'check') as check, \
                patch.object(self.entry,'run') as run, patch('sys.stdout'):
            report=Path(tmp)/'report'
            report.mkdir()
            old=report/'07_previous.docx'
            old.write_bytes(b'previous')
            with self.assertRaisesRegex(SystemExit,'Layout review failed'):
                self.entry.generate()
            draft,=report.glob('08_*_미승인.docx')
            self.assertEqual(set(report.iterdir()),{old,draft})
            def simulate(script,folder,*args):
                self.assertEqual(folder.parent, Path(tmp)/'results/lidocaine')
                if script.name=='typeset.py':
                    (folder/'report.docx').write_bytes(b'mock-result')
            run.side_effect=simulate
            result=self.entry.generate()
            self.assertTrue(result.name.startswith('09_') and '미승인' not in result.name)
            self.assertEqual(result.read_bytes(),b'mock-result')
            self.assertEqual(old.read_bytes(),b'previous')
            self.assertEqual(check.call_count,2)


class FigureTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)
        self.source = self.root / 'synthetic.csv'
        self.source.write_text('x,y\n0,1\n1,\n2,3\n', encoding='utf-8')
        self.fig, self.ax = plt.subplots(figsize=(6, 3), layout='constrained')
        self.ax.plot([0, 1, 2], [1, np.nan, 3], marker='o')
        self.ax.set_title('Synthetic observations across indices')
        self.meta = {'figure_id': 'SYNTHETIC', 'purpose': 'offline export test only',
                     'units': {'x': 'index', 'y': 'arbitrary'}, 'n': 3,
                     'transformations': [], 'missing_data': 'NaN retained as a gap',
                     'uncertainty': None, 'seed': None, 'font': 'DejaVu Sans'}

    def tearDown(self):
        plt.close(self.fig)
        self.folder.cleanup()

    def test_style_is_scoped_and_does_not_change_data(self):
        before = matplotlib.rcParams['axes.prop_cycle']
        values = self.ax.lines[0].get_ydata().copy()
        with report_style(require_korean=False) as font:
            self.assertTrue(font)
            self.ax.set(xlabel='Index', ylabel='Value (arbitrary)')
        self.assertEqual(matplotlib.rcParams['axes.prop_cycle'], before)
        np.testing.assert_equal(values, self.ax.lines[0].get_ydata())

    def test_font_selection_uses_installed_korean_fallback(self):
        from matplotlib import font_manager
        with patch.object(font_manager.fontManager, 'ttflist', [SimpleNamespace(name='Malgun Gothic')]):
            self.assertEqual(select_report_font(), 'Malgun Gothic')
        with patch.object(font_manager.fontManager, 'ttflist', []):
            with self.assertRaises(RuntimeError):
                select_report_font()

    def test_exports_real_files_and_source_hashes_without_overwrite(self):
        stem = self.root / 'figure'
        data = export_figure(self.fig, stem, sources=[self.source], provenance=self.meta,
                             formats=('png', 'pdf', 'svg'))
        self.assertEqual(len(data['outputs']), 3)
        self.assertEqual(data['sources'][0]['sha256'], hashlib.sha256(self.source.read_bytes()).hexdigest())
        for output in data['outputs']:
            path = Path(output['path'])
            self.assertGreater(path.stat().st_size, 0)
            self.assertEqual(output['sha256'], hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertEqual(json.loads((self.root / 'figure.figure.json').read_text(encoding='utf-8'))['visual_review'], 'pending')
        with self.assertRaises(FileExistsError):
            export_figure(self.fig, stem, sources=[self.source], provenance=self.meta)

    def test_untitled_figure_is_rejected(self):
        self.ax.set_title('')
        with self.assertRaises(ValueError):
            export_figure(self.fig, self.root / 'untitled', sources=[self.source], provenance=self.meta)
        self.assertFalse((self.root / 'untitled.png').exists())

    def test_missing_provenance_is_rejected_before_export(self):
        with self.assertRaises(ValueError):
            export_figure(self.fig, self.root / 'invalid', sources=[self.source], provenance={})
        self.assertFalse((self.root / 'invalid.png').exists())


if __name__ == '__main__':
    unittest.main()
