import logging

from django.conf import settings
from django.apps import AppConfig
import importlib.util


logger = logging.getLogger(__name__)


class ApschedulerRunnerConfig(AppConfig):
    name = 'apscheduler_runner'
    scheduler = None

    def ready(self):
        self.setup_module_scheduled_tasks()

    def setup_module_scheduled_tasks(self):
        if settings.SCHEDULER_AUTOSTART:
            self._add_module_tasks_to_core_scheduler()

    def _add_module_tasks_to_core_scheduler(self):
        """Hands each module's ``scheduled_tasks.schedule_tasks`` core's scheduler, which core starts with
        SCHEDULER_AUTOSTART. A second scheduler on the same job store would run each stored job too."""
        from core.scheduler import scheduler

        self.scheduler = scheduler
        for app in settings.OPENIMIS_APPS:
            self.__add_module_tasks_to_scheduler(app)

    def __add_module_tasks_to_scheduler(self, app_):
        spec = importlib.util.find_spec(f"{app_}.scheduled_tasks")
        if spec:
            try:
                app = __import__(f"{app_}.scheduled_tasks")
                app.scheduled_tasks.schedule_tasks(self.scheduler)
                logger.debug(f"{app_} tasks scheduled")
            except Exception as exc:
                logger.debug(f"{app_}: unknown exception occurred during registering scheduled tasks: {exc}")
        else:
            logger.debug(f"{app_} has no scheduled_tasks module, skipping")
        
