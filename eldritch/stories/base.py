import abc
from eldritch import cards
from eldritch import characters
from eldritch import events


class StoryResult(cards.Card, metaclass=abc.ABCMeta):
  @abc.abstractmethod
  def __init__(self, name, deck="specials", passive_bonuses=None):
    super().__init__(
      name, None, deck=deck, active_bonuses={}, passive_bonuses=passive_bonuses or {}
    )

  def get_trigger(self, event, owner, state):
    if isinstance(event, events.KeepDrawn) and event.drawn == [self]:
      return self.get_in_play_event(owner)
    return None

  def get_in_play_event(self, owner: characters.Character):  # pylint: disable=unused-argument
    return events.Nothing()


class Story(cards.Card, metaclass=abc.ABCMeta):
  @abc.abstractmethod
  def __init__(self, name, pass_result, fail_result):
    super().__init__(name, None, "specials", active_bonuses={}, passive_bonuses={})
    self.results = {True: pass_result, False: fail_result}

  def advance_story(self, character, pass_story):
    return events.Sequence(
      [
        events.DiscardSpecific(character, [self]),
        events.DrawSpecific(character, "specials", self.results[pass_story]),
      ],
      character,
    )


class ResearcherStory(Story):
  def __init__(self):
    super().__init__("Breaking the Chain", "Broken Chain", "Inevitability")

  def get_trigger(self, event, owner, state):
    if (
      isinstance(event, events.SpawnGate)
      and event.opened is False
      and state.places[event.location_name].sealed
    ):
      return events.AddToken(self, "clue", owner)
    if isinstance(event, events.AddToken) and self.tokens["clue"] >= 5:
      return self.advance_story(owner, True)
    if isinstance(event, events.IncreaseTerror) and state.terror >= 5:
      return self.advance_story(owner, False)
    return None


class ResearcherPass(StoryResult):
  def __init__(self):
    super().__init__("Broken Chain")

  def get_trigger(self, event, owner, state):
    if isinstance(event, events.KeepDrawn) and self.handle in event.kept:
      choose_gate = events.GateChoice(owner, "Choose a gate to close and seal.")
      return events.Sequence(
        [
          choose_gate,
          events.CloseGate(owner, choose_gate, force_seal=True, can_take=False, can_seal=False),
        ],
        character=owner,
      )
    return None


class ResearcherFail(StoryResult):
  def __init__(self):
    super().__init__("Inevitability")

  def get_modifier(self, other, attribute):
    if attribute == "gate_limit":
      return -1
    return 0


def CreateStories():
  return {c.name: c for c in [ResearcherStory(), ResearcherPass(), ResearcherFail()]}
