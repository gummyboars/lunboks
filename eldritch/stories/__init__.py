# pylint: disable=useless-import-alias

from eldritch.stories import base
from eldritch.stories import seaside


def CreateStories(expansions):
  chars = base.CreateStories()
  if "seaside" in expansions:
    chars.update(seaside.CreateStories())
  return chars
