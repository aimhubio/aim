import os
import tempfile
import unittest
from unittest import mock

from aim.storage.rockscontainer import DEFAULT_AIM_MAX_OPEN_FILES, RocksContainer, get_max_open_files


class TestRocksContainerOpenFiles(unittest.TestCase):
    def test_max_open_files_is_bounded_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            container = RocksContainer(path=os.path.join(tmp, 'test-container'))
            try:
                self.assertGreater(container._db_opts['max_open_files'], 0)
            finally:
                container.close()

    @mock.patch.dict(os.environ, {'AIM_MAX_OPEN_FILES': '256'})
    def test_max_open_files_from_environment(self):
        with tempfile.TemporaryDirectory() as tmp:
            container = RocksContainer(path=os.path.join(tmp, 'test-container'))
            try:
                self.assertEqual(256, container._db_opts['max_open_files'])
            finally:
                container.close()

    @mock.patch.dict(os.environ, {'AIM_MAX_OPEN_FILES': 'invalid'})
    def test_max_open_files_invalid_environment_falls_back_to_default(self):
        self.assertEqual(DEFAULT_AIM_MAX_OPEN_FILES, get_max_open_files())

    @mock.patch.dict(os.environ, {'AIM_MAX_OPEN_FILES': '-1'})
    def test_max_open_files_unlimited_from_environment(self):
        self.assertEqual(-1, get_max_open_files())
