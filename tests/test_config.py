import os
import tempfile
import unittest
from pathlib import Path

from amartya_multispeaker import config


class ConfigTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = os.environ.get("XDG_CONFIG_HOME")
        os.environ["XDG_CONFIG_HOME"] = self.tmp.name

    def tearDown(self):
        if self.old is None:
            os.environ.pop("XDG_CONFIG_HOME", None)
        else:
            os.environ["XDG_CONFIG_HOME"] = self.old
        self.tmp.cleanup()

    def test_missing_file_means_all_outputs(self):
        self.assertIsNone(config.load_enabled_outputs())

    def test_round_trip(self):
        config.save_enabled_outputs(["speaker_a", "speaker_c"])
        self.assertEqual(
            config.load_enabled_outputs(), ["speaker_a", "speaker_c"]
        )

    def test_empty_list_is_saved_as_no_outputs(self):
        config.save_enabled_outputs([])
        self.assertEqual(config.load_enabled_outputs(), [])

    def test_comments_blanks_and_duplicates(self):
        path = config.outputs_file()
        path.parent.mkdir(parents=True)
        path.write_text("# c\n\n  a  \na\nb\n")
        self.assertEqual(config.load_enabled_outputs(), ["a", "b"])

    def test_bad_names_never_break_the_format(self):
        config.save_enabled_outputs(["ok", "bad\nname", ""])
        self.assertEqual(config.load_enabled_outputs(), ["ok"])

    def test_no_temp_files_left_behind(self):
        config.save_enabled_outputs(["a"])
        left = [p.name for p in config.outputs_file().parent.iterdir()]
        self.assertEqual(left, ["outputs.conf"])


if __name__ == "__main__":
    unittest.main()
