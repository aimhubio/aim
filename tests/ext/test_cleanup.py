import threading
import unittest

from unittest.mock import MagicMock

from aim.ext.cleanup import AutoClean
from aim.ext.transport.tracking import UnauthorizedRequestError
from aim.sdk.reporter import RunStatusReporter
from aim.sdk.run import BasicRunAutoClean


class _DummyResource:
    pass


class _FailingClean(AutoClean):
    PRIORITY = 90

    def __init__(self, instance, exc):
        super().__init__(instance)
        self.exc = exc

    def _close(self):
        raise self.exc


class _RecordingClean(AutoClean):
    PRIORITY = 10

    def __init__(self, instance, closed_list):
        super().__init__(instance)
        self.closed_list = closed_list

    def _close(self):
        self.closed_list.append(True)


class TestAutoClean(unittest.TestCase):
    def test_cleanup_does_not_hang_when_finalizer_raises(self):
        closed = []
        failing_obj = _DummyResource()
        ok_obj = _DummyResource()
        _FailingClean(failing_obj, UnauthorizedRequestError('expired'))
        _RecordingClean(ok_obj, closed)

        t = threading.Thread(target=AutoClean.cleanup, daemon=True)
        t.start()
        t.join(timeout=5)

        self.assertFalse(t.is_alive(), 'AutoClean.cleanup() hung after finalizer exception')
        self.assertEqual(closed, [True])

    def test_basic_run_autoclean_closes_checkins_and_lock_on_heartbeat_error(self):
        run = MagicMock()
        run.read_only = False
        run.hash = 'abc123'
        run.extra_resources = []
        run.repo.is_remote_repo = False
        run._heartbeat = MagicMock()
        run._heartbeat.stop.side_effect = UnauthorizedRequestError('expired')
        run._checkins = MagicMock()
        run._lock = MagicMock()

        cleaner = BasicRunAutoClean(run)
        cleaner._close()

        run._heartbeat.stop.assert_called_once()
        run._checkins.close.assert_called_once()
        run._lock.release.assert_called_once()

    def test_reporter_close_does_not_hang_when_touch_raises(self):
        file_mgr = MagicMock()
        file_mgr.poll.return_value = None
        file_mgr.touch.side_effect = UnauthorizedRequestError('expired')

        reporter = RunStatusReporter('run123', file_mgr)
        t = threading.Thread(target=reporter.close, daemon=True)
        t.start()
        t.join(timeout=5)

        self.assertFalse(t.is_alive(), 'RunStatusReporter.close() hung after file_mgr.touch error')
