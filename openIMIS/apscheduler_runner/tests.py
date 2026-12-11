import importlib.machinery
import sys
import types
from unittest import mock

from apscheduler.schedulers.base import BaseScheduler
from django.apps import apps
from django.test import SimpleTestCase, override_settings

FAKE_APP = "apscheduler_runner_fake_app"


def _fake_app(received):
    """A module ``FAKE_APP`` with a ``scheduled_tasks.schedule_tasks`` recording the scheduler it is given."""
    package = types.ModuleType(FAKE_APP)
    package.__path__ = []
    package.__spec__ = importlib.machinery.ModuleSpec(FAKE_APP, None, is_package=True)
    tasks = types.ModuleType(f"{FAKE_APP}.scheduled_tasks")
    tasks.__spec__ = importlib.machinery.ModuleSpec(f"{FAKE_APP}.scheduled_tasks", None)
    tasks.schedule_tasks = received.append
    package.scheduled_tasks = tasks
    return {FAKE_APP: package, f"{FAKE_APP}.scheduled_tasks": tasks}


@override_settings(SCHEDULER_AUTOSTART=True, OPENIMIS_APPS=[FAKE_APP])
class ModuleScheduledTasksTest(SimpleTestCase):
    """The modules' scheduled tasks are added to core's scheduler; the runner starts no scheduler of its own."""

    def test_the_module_tasks_go_to_core_scheduler_and_no_second_scheduler_starts(self):
        received = []
        core_scheduler = mock.Mock(name="core.scheduler.scheduler")
        config = apps.get_app_config("apscheduler_runner")
        with mock.patch.dict(sys.modules, _fake_app(received)), \
                mock.patch("core.scheduler.scheduler", core_scheduler), \
                mock.patch.object(BaseScheduler, "start") as started, \
                mock.patch.object(config, "scheduler", None):
            config.setup_module_scheduled_tasks()
            self.assertIs(config.scheduler, core_scheduler)
        self.assertEqual(received, [core_scheduler])
        started.assert_not_called()
        core_scheduler.start.assert_not_called()

    @override_settings(SCHEDULER_AUTOSTART=False)
    def test_without_autostart_nothing_is_scheduled(self):
        received = []
        with mock.patch.dict(sys.modules, _fake_app(received)), \
                mock.patch.object(BaseScheduler, "start") as started:
            apps.get_app_config("apscheduler_runner").setup_module_scheduled_tasks()
        self.assertEqual(received, [])
        started.assert_not_called()
