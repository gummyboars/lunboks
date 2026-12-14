
from eldritch.test_events import EventTest
from eldritch.stories import base as base_stories
from eldritch import events


class TestResearcherStory(EventTest):
  def setUp(self):
    super().setUp()
    self.story = base_stories.ResearcherStory()
    self.state.specials.append(base_stories.ResearcherFail())
    self.state.specials.append(base_stories.ResearcherPass())
    self.char.possessions.append(self.story)
    self.story.tokens["clues"] = 0

  def testGateOpens(self):
    self.state.event_stack.append(events.OpenGate("Square"))
    self.resolve_until_done()
    self.assertEqual(self.story.tokens["clues"], 0)
    self.assertIn(self.story, self.char.possessions)

  def testGateBlocked(self):
    self.state.places["Square"].sealed = True
    self.state.event_stack.append(events.OpenGate("Square"))
    self.resolve_until_done()
    self.assertEqual(self.story.tokens["clues"], 1)
    self.assertIn(self.story, self.char.possessions)

  def testGateBlockedAndPassNoGates(self):
    self.story.tokens["clues"] = 4
    self.state.places["Square"].sealed = True
    self.state.event_stack.append(events.OpenGate("Square"))
    self.resolve_until_done()
    self.assertNotIn(self.story, self.char.possessions)
    self.assertTrue(any(pos.name == "Broken Chain" for pos in self.char.possessions))

  def testGateBlockedAndPassOneGate(self):
    self.story.tokens["clues"] = 4
    self.state.places["Square"].sealed = True
    self.state.event_stack.append(events.OpenGate("Woods"))
    self.resolve_until_done()
    self.state.event_stack.append(events.OpenGate("Square"))
    self.resolve_until_done()
    self.assertNotIn(self.story, self.char.possessions)
    self.assertTrue(any(pos.name == "Broken Chain" for pos in self.char.possessions))
    self.assertIsNone(self.state.places["Woods"].gate)

  def testGateBlockedAndPassTwoGate(self):
    self.story.tokens["clues"] = 4
    self.state.places["Square"].sealed = True
    self.state.event_stack.append(events.OpenGate("Society"))
    self.resolve_until_done()
    self.state.event_stack.append(events.OpenGate("Woods"))
    self.resolve_until_done()
    self.state.event_stack.append(events.OpenGate("Square"))
    choice = self.resolve_to_choice(events.GateChoice)
    self.assertListEqual(choice.choices, ["Society", "Woods"])
    choice.resolve(self.state, "Woods")
    self.resolve_until_done()
    self.assertNotIn(self.story, self.char.possessions)
    self.assertTrue(any(pos.name == "Broken Chain" for pos in self.char.possessions))
    self.assertIsNone(self.state.places["Woods"].gate)

  def testFailStory(self):
    self.state.event_stack.append(events.IncreaseTerror(5))
    self.resolve_until_done()
    self.assertNotIn(self.story, self.char.possessions)
    self.assertTrue(any(pos.name == "Inevitability" for pos in self.char.possessions))

  def testFailStoryAwakenImmediately(self):
    unstable_places = [
      place for place in self.state.places.values() if place.is_unstable(self.state)
    ]
    for _, place in zip(range(7), unstable_places, strict=False):
      self.state.event_stack.append(events.OpenGate(place.name))
      self.resolve_until_done()
    self.state.event_stack.append(events.IncreaseTerror(5))
    self.resolve_until_done()
    self.assertEqual(self.state.game_stage, "awakened")
    self.assertNotIn(self.story, self.char.possessions)
    self.assertTrue(any(pos.name == "Inevitability" for pos in self.char.possessions))
