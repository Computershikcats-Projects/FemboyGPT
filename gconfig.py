import os
import shutil

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))


def copy_config(def_config_path=None, usr_config_path=None):
    """Create the private config from the safe template, never overwriting it."""
    def_config_path = def_config_path or os.path.join(ROOT_DIR, "config_def.py")
    usr_config_path = usr_config_path or os.path.join(ROOT_DIR, "config.py")
    if os.path.exists(usr_config_path):
        return False
    if not os.path.exists(def_config_path):
        return False
    shutil.copy2(def_config_path, usr_config_path)
    return True


copy_config()
