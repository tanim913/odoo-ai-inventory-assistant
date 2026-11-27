from . import models
from . import controllers


def post_init_hook(env):
    """Load the masterclass dataset right after installation."""
    env['ntech.ai.demo'].action_load_demo_data()
