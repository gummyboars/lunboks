from __future__ import annotations
import typing

from eldritch import events, values
from .base import Story, StoryResult

if typing.TYPE_CHECKING:
  from eldritch.eldritch import GameState


class FarmhandStory(Story):
  def __init__(self):
    super().__init__("Where's Pa", "There's Pa", "The Boy Who Learned Fear")

  def get_trigger(self, event, owner, state):
    if (
      isinstance(event, events.Check)
      and event.check_type == "horror"
      and event.character == owner
      and not event.success
    ):
      return self.advance_story(owner, False)
    return None

  def get_usable_interrupt(self, event, owner, state):
    if (
      isinstance(event, events.SliderInput)
      and event.character == owner
      and owner.place.name == "Train"
    ):
      return events.BinarySpend(
        owner,
        spend_type="clues",
        quantity=5,
        prompt="Spend 5 clues to find Pa?",
        rich_choice="Yes",
        rich_event=self.advance_story(owner, True),
        poor_choice="No",
      )
    return None


class FarmhandStoryPass(StoryResult):
  def __init__(self):
    super().__init__("There's Pa", deck="allies", passive_bonuses={"will": 1, "lore": 1})

  def get_interrupt(self, event, owner, state):
    if (
      isinstance(event, events.DiscardSpecific)
      and event.character == owner
      and event.to_box is False
    ):
      items = event.items
      if isinstance(items, events.ItemChoice) and items.chosen is not None:
        items = event.items.chosen
      others = [item for item in items if item is not self]
      seq = [
        events.CancelEvent(event),
        events.DiscardSpecific(event.character, [self], to_box=True),
      ]
      if others:
        seq.append(events.DiscardSpecific(event.character, others, to_box=False))
      return events.Sequence(seq, character=event.character)
    return None


class FarmhandStoryFail(StoryResult):
  def __init__(self):
    super().__init__("The Boy Who Learned Fear", passive_bonuses={"max_sanity": -1})

  def get_trigger(self, event, owner, state):
    if isinstance(event, events.KeepDrawn) and self.handle in event.kept:
      return events.CapStatsAtMax(owner)
    return None


class SpyStory(Story):
  def __init__(self):
    super().__init__("Who's In Charge", "Exposed to Light", "Shadows")

  def get_trigger(self, event, owner, state):
    if (
      isinstance(event, events.GainOrLoss)
      and state.turn_phase == "encounter"
      and any(isinstance(e, (events.Encounter, events.GateEncounter)) for e in state.event_stack)
    ):
      clues = event.gains.get("clues", 0)
      if isinstance(clues, values.Calculation):
        clues = clues.value(state)
      elif not isinstance(clues, int):
        raise ValueError("Something went wrong with the clues type")
      if clues >= 2:
        return self.advance_story(owner, True)
    if isinstance(event, events.SpawnGate) and event.clues_removed >= 2:
      return self.advance_story(owner, False)
    return super().get_trigger(event, owner, state)


class SpyStoryPass(StoryResult):
  def __init__(self):
    super().__init__("Exposed to Light")

  def get_spend_amount(self, event, owner, state: GameState):
    if not isinstance(event, events.SpendChoice) or event.is_done():
      return None
    if (
      event.character != owner
      or state.turn_phase != "upkeep"
      or not any(isinstance(e, events.SliderInput) for e in state.event_stack)
    ):
      return None
    if self.handle in event.spent_handles() and not self.exhausted:
      return False
    return {"sanity": 1}

  def get_spend_event(self, owner):
    return events.ExhaustAsset(owner, self)


class SpyStoryFail(StoryResult):
  def __init__(self):
    super().__init__("Shadows")

  def get_bonus(self, check_type, attributes, owner, state: GameState | None):
    if check_type == "abnormal_focus":
      return -1
    return 0


def CreateStories():
  return {
    c.name: c
    for c in [
      FarmhandStory(),
      FarmhandStoryPass(),
      FarmhandStoryFail(),
      SpyStory(),
      SpyStoryPass(),
      SpyStoryFail(),
    ]
  }
