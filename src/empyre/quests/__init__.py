"""The quests package is its menu: 'empyre quests' runs quests/main.py, as 'empyre town' runs town/main.py.

Each quest is a folder with its own main.py, like town/. This package re-exports the menu's skeleton functions
(init, access, buildargs, main), which the framework checks on the package.
"""

from .main import *  # noqa: F401,F403
