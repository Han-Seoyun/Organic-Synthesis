"""The Windows CLI must work with an agent's reduced PATH."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import windows_tools as tools


class DiscoveryTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "복제 폴더"
        self.root.mkdir()

    def make(self, path, programs):
        path.mkdir(parents=True, exist_ok=True)
        for name in programs:
            (path / (name + '.exe')).touch()
        return path

    def test_winget_bundle_beats_partial_path(self):
        partial = self.make(self.root/'partial', ['pdfinfo', 'pdftoppm'])
        full = self.make(self.root/'Microsoft/WinGet/Packages/oschwartz10612.Poppler_source/poppler-1/Library/bin', tools.PDF)
        with patch.dict(os.environ, {'PATH':str(partial), 'LOCALAPPDATA':str(self.root)}, clear=True):
            self.assertEqual(tools.poppler_dir(), full)
            self.assertFalse(tools.office_dir())

    def test_nonstandard_locations(self):
        office = self.make(self.root/'office', ['soffice'])
        poppler = self.make(self.root/'pdf', tools.PDF)
        with patch.dict(os.environ, {'REPORT_OFFICE_BIN':str(office), 'REPORT_POPPLER_BIN':str(poppler)}, clear=True):
            self.assertEqual(tools.office_dir(), office)
            self.assertEqual(tools.poppler_dir(), poppler)
            (poppler/'pdfimages.exe').unlink()
            self.assertFalse(tools.poppler_dir())

    def test_default_office_directory_without_path(self):
        target = self.make(self.root/'LibreOffice/program', ['soffice'])
        with patch.dict(os.environ, {'ProgramFiles':str(self.root)}, clear=True):
            self.assertEqual(tools.office_dir(), target)
