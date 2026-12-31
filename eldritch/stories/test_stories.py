from unittest import mock

from eldritch.test_events import EventTest
from eldritch.stories import base as base_stories, seaside as seaside_stories
from eldritch import abilities, characters, events, location_specials, mythos
from eldritch.encounters.location import base as encounters


class TestResearcherStory(EventTest):
  def setUp(self):
    super().setUp()
    self.story = base_stories.ResearcherStory()
    self.state.specials.append(base_stories.ResearcherStoryFail())
    self.state.specials.append(base_stories.ResearcherStoryPass())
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
    self.assertIn("Broken Chain", [pos.name for pos in self.char.possessions])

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

  def testGateNotOpenedMonsterSurge(self):
    self.assertEqual(self.story.tokens["clues"], 0)
    self.state.places["Woods"].gate = self.state.gates.popleft()
    self.state.event_stack.append(events.OpenGate("Woods"))
    self.resolve_until_done()
    self.assertEqual(self.story.tokens["clues"], 0)

  def testGateNotOpenedScientist(self):
    self.assertEqual(self.story.tokens["clues"], 0)
    scientist = characters.base.Scientist()
    scientist.possessions.append(abilities.base.FluxStabilizer())
    scientist.place = self.state.places["Woods"]
    self.state.characters.append(scientist)
    self.assertFalse(self.state.places["Woods"].is_unstable(self.state))
    self.state.event_stack.append(events.OpenGate("Woods"))
    self.resolve_until_done()
    self.assertEqual(self.story.tokens["clues"], 0)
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


class TestFarmhandStory(EventTest):
  def setUp(self):
    super().setUp()
    self.story = seaside_stories.FarmhandStory()
    self.story_pass = seaside_stories.FarmhandStoryPass()
    self.state.specials.append(self.story_pass)
    self.state.specials.append(seaside_stories.FarmhandStoryFail())
    self.char.possessions.append(self.story)

  def testFarmhandPass(self):
    # No option if in wrong place
    self.char.clues = 5
    self.char.place = self.state.places["Woods"]
    self.state.event_stack.append(events.Upkeep(self.char))
    choice = self.resolve_to_choice(events.SliderInput)
    self.assertFalse(self.state.usables)
    choice.resolve(self.state, "done", None)
    self.resolve_until_done()
    # In the right place and can spend
    self.char.place = self.state.places["Train"]
    self.state.event_stack.append(events.Upkeep(self.char))
    story = self.resolve_to_usable(0, "Where's Pa")
    self.state.event_stack.append(story)
    choice = self.resolve_to_choice(events.SpendChoice)
    self.spend("clues", 5, choice)
    choice.resolve(self.state, "Yes")
    self.resolve_to_choice(events.SliderInput)
    self.assertEqual(self.char.clues, 0)
    self.assertNotIn(self.story, self.char.possessions)
    self.assertIn(self.story_pass, self.char.possessions)
    self.assertEqual(self.char.lore(self.state, check=True), self.char.base_lore() + 1)
    self.assertEqual(self.char.will(self.state, check=True), self.char.base_will() + 1)

  def testDiscardPa(self):
    self.char.possessions.remove(self.story)
    self.state.specials.remove(self.story_pass)
    self.char.possessions.append(self.story_pass)
    self.char.place = self.state.places["Downtown"]
    self.state.rumor = mythos.base.Mythos63()
    self.state.event_stack.append(events.EncounterPhase(self.char))
    choice = self.resolve_to_choice(events.MultipleChoice)
    choice.resolve(self.state, "Yes")
    discard_choice = self.resolve_to_choice(events.ItemCountChoice)
    self.choose_items(discard_choice, ["There's Pa"])
    self.resolve_until_done()
    self.assertNotIn(self.story_pass, self.char.possessions)
    self.assertNotIn(self.story_pass, self.state.allies)
    self.assertNotIn(self.story_pass, self.state.specials)

  def testFarmhandFailNotMaxSanity(self):
    self.char.sanity = 3
    with mock.patch.object(events.random, "randint", new=mock.MagicMock(return_value=5)):
      self.state.event_stack.append(events.Check(self.char, "horror", 0))
      self.resolve_until_done()
    self.assertIn(self.story, self.char.possessions)
    with mock.patch.object(events.random, "randint", new=mock.MagicMock(return_value=2)):
      self.state.event_stack.append(events.Check(self.char, "horror", 0))
      self.resolve_until_done()
    self.assertNotIn(self.story, self.char.possessions)
    self.assertIn("The Boy Who Learned Fear", [c.name for c in self.char.possessions])
    self.assertEqual(self.char.sanity, 3)
    self.assertEqual(self.char.max_sanity(self.state), 4)

  def testFarmhandFailMaxSanity(self):
    with mock.patch.object(events.random, "randint", new=mock.MagicMock(return_value=5)):
      self.state.event_stack.append(events.Check(self.char, "horror", 0))
      self.resolve_until_done()
    self.assertIn(self.story, self.char.possessions)
    with mock.patch.object(events.random, "randint", new=mock.MagicMock(return_value=2)):
      self.state.event_stack.append(events.Check(self.char, "horror", 0))
      self.resolve_until_done()
    self.assertNotIn(self.story, self.char.possessions)
    self.assertIn("The Boy Who Learned Fear", [c.name for c in self.char.possessions])
    self.assertEqual(self.char.sanity, self.char.max_sanity(self.state))


class TestSpyStory(EventTest):
  def setUp(self):
    super().setUp()
    # self.char = characters.seaside.Spy()
    self.char.possessions.append(abilities.seaside.AbnormalFocus())
    self.char.possessions.append(abilities.seaside.BreakingTheLimits())
    self.story = seaside_stories.SpyStory()
    self.story_pass = seaside_stories.SpyStoryPass()
    self.story_fail = seaside_stories.SpyStoryFail()
    self.state.specials.append(self.story_pass)
    self.state.specials.append(self.story_fail)
    self.char.possessions.append(self.story)
    self.gate = self.state.gates.pop()
    self.char.trophies.append(self.gate)

  def testNotPassOnMovementClues(self):
    self.state.places["Roadhouse"].clues = 2
    self.assertEqual(self.char.clues, 0)
    self.state.turn_phase = "movement"
    self.state.event_stack.append(events.Movement(self.char))
    movement = self.resolve_to_choice(events.CityMovement)
    movement.resolve(self.state, "Roadhouse")
    movement = self.resolve_to_choice(events.CityMovement)
    movement.resolve(self.state, "done")
    self.resolve_until_done()
    self.assertEqual(self.char.clues, 2)
    self.assertIn(self.story, self.char.possessions)

  def testNotPassOnLocationEncounter(self):
    self.char.place = self.state.places["Science"]
    self.char.clues = 0
    self.state.turn_phase = "encounter"
    specials = location_specials.CreateFixedEncounters()
    for location_name, fixed_encounters in specials.items():
      self.state.places[location_name].fixed_encounters.extend(fixed_encounters)
    self.state.event_stack.append(events.EncounterPhase(self.char))
    choice = self.resolve_to_choice(events.MultipleChoice)
    self.toggle_spend(0, self.gate.handle, choice)
    choice.resolve(self.state, "Gain 2 clues")
    self.resolve_until_done()
    self.assertIn(self.story, self.char.possessions)
    self.assertNotIn(self.story_pass, self.char.possessions)
    self.assertEqual(self.char.clues, 2)

  def testPass(self):
    starting_sanity = self.char.sanity
    # Normal Upkeep
    self.state.turn_phase = "upkeep"
    self.state.event_stack.append(events.Upkeep(self.char))
    self.resolve_to_usable(0, "Breaking the Limits")
    self.state.event_stack.append(self.state.usables[0]["Breaking the Limits"])
    choice = self.resolve_to_choice(events.MultipleChoice)
    self.assertFalse(self.state.spendables)
    choice.resolve(self.state, "No")
    choice = self.resolve_to_choice(events.SliderInput)
    choice.resolve(self.state, "done", None)
    self.resolve_until_done()
    self.assertEqual(self.char.sanity, starting_sanity)

    # Pass the story
    self.char.fight_will_slider = 1
    self.char.place = self.state.places["Roadhouse"]
    self.assertEqual(self.char.will(self.state), 3)
    encounter_cards = [
      encounters.EncounterCard("DummyEasttown", {"Roadhouse": encounters.Roadhouse6})
    ]
    self.char.place.neighborhood.encounters = encounter_cards
    self.state.turn_phase = "encounter"
    self.assertEqual(self.char.place.name, "Roadhouse")
    self.state.event_stack.append(events.EncounterPhase(self.char))
    with mock.patch.object(events.random, "randint", new=mock.MagicMock(return_value=5)):
      self.resolve_until_done()
    self.assertNotIn(self.story, self.char.possessions)
    self.assertIn(self.story_pass, self.char.possessions)

    # Improved Upkeep
    self.state.turn_phase = "upkeep"
    self.state.event_stack.append(events.Upkeep(self.char))
    self.resolve_to_usable(0, "Breaking the Limits")
    self.state.event_stack.append(self.state.usables[0]["Breaking the Limits"])
    choice = self.resolve_to_choice(events.MultipleChoice)
    self.assertEqual(self.state.spendables[0].keys(), {self.story_pass.handle})
    self.toggle_spend(0, self.story_pass.handle, choice)
    choice.resolve(self.state, "Yes")
    choice = self.resolve_to_choice(events.SliderInput)
    choice.resolve(self.state, "done", None)
    self.resolve_until_done()
    self.assertEqual(self.char.sanity, starting_sanity)

    self.assertEqual(self.char.sanity, starting_sanity)

  def testFail(self):
    self.assertEqual(self.char.bonus("abnormal_focus", self.state), 5)
    self.state.turn_phase = "mythos"
    self.state.places["Isle"].clues = 2
    self.state.mythos.append(mythos.base.Mythos2())
    self.state.event_stack.append(events.Mythos(None, first_turn=False))
    self.resolve_until_done()
    self.assertNotIn(self.story, self.char.possessions)
    self.assertIn(self.story_fail, self.char.possessions)
    self.assertEqual(self.state.places["Isle"].clues, 0)
    self.assertEqual(self.char.bonus("abnormal_focus", self.state), 4)
