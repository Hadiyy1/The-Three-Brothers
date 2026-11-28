"""Regression checks for preserved content and the explicitly repaired branches.

Run: python3 -m unittest discover -s tests -v
The immutable fixture is the unmodified c01cab3 source's syntax tree. These tests
do not emulate the game; in-engine conditions, scheduling and scope propagation
remain subject to the runtime scenarios in PORTING-1.15.md.
"""

from copy import deepcopy
import hashlib
import json
import struct
from pathlib import Path
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from check_mod import audit
from collect_reference import collect
from paradox_script import ParseError, canonical, object_key, parse, read, walk

UPSTREAM = json.loads((ROOT / "tests/fixtures/upstream_structure.json").read_text(encoding="utf-8"))

# Canonical payloads from pre-repair commit be82e91e09d83bf1b16c6c6f72e7d8a271c47079,
# after removing only the two contradictory country-gate blocks. These preserve
# every other condition, one-time flag, date, localization reference and effect;
# the fire event's separately recorded ownership repair is normalized below.
# The upstream fixture stores event IDs, not event trees; .20 also includes a
# previously recorded repair, so this compatibility checkpoint is the baseline.
SWEDISH_FLAVOR_PAYLOAD_SHA256 = {
    "sweden_flavor.19": "60292daac46d879849ac1f5b3ece37de694fb43a90145dc82e55740b3bb6744c",
    "sweden_flavor.20": "5372f4bb6d4c11025bfbd3dffbbf9891d559f992920d0852b9a8e147e84b72b7",
    "sweden_flavor.21": "8470b006ff2f9af599063fe7c8ed4a23a7cbe2bdb15156493133df7e8ff7116f",
    "sweden_flavor.22": "a9bdb75523f51b99fe9996b2f5619477dac3ebd9be4a4aa7d6d1ea588b2d2a85",
    "sweden_flavor.23": "629615956fdadae04de179aa2f6d49f7478514106de08f4d3db801b2b25f3a46",
    "sweden_flavor.24": "b88afc25742cd69c193c376602f7724b4f785a79aea8d17e99e8f362467486ec",
    "sweden_flavor.25": "cbbcdd3b5bd61236e20d3dc6ed70623efecd17f3a8fb000d19df72e5761f246d",
    "sweden_flavor.26": "04102e205dd449366dfa578aa6f944a23643701c95c73fc4e1ff4a6be4ddd3df",
    "sweden_flavor.30": "f22b852b507c779ff6e93b1bbd9ec8b96cb074e83395950801dc3e40cc12e4bb",
    "sweden_flavor.31": "4ef20dae0b8ebaedf5416076b5465fc25a8bc75bff60a96815489ab7f5a77bcc",
    "sweden_flavor.34": "dc8b77b55c356d7f6488c048f17e917bcb39e0e3d64425395d03d57e33701842",
    "sweden_flavor.35": "22cc468a1cdcd9801674a72783409135868d17848ff4c5633bef5cb96a735019",
    "sweden_flavor.36": "5e1c7412c9353b2762dafe66b8649a97b0b2a2d58283902598a5b100febf7aa2",
}
SWEDISH_MONTHLY_EVENTS = tuple(SWEDISH_FLAVOR_PAYLOAD_SHA256)
# Full .9 payload before the adjoining Sundsvall repair, commit a000298224cd324451dc1699d20b52c28bb7a13b.
SUNDSVALL_EVENT_SHA256 = "3adf1df8257a061406bbef690989c0ae6e7383b3a29ac38fda8e219cf3fba8bf"
JE_SCOPE_REVIEW_CODES = {"JE_COUNTRY_STATE_EVENT_REVIEW", "JE_EVENT_CONTEXT_REVIEW"}


def normalized(node):
    return json.loads(json.dumps(canonical(node)))


def tree_sha256(tree):
    return hashlib.sha256(json.dumps(tree, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def definitions(directory):
    return {object_key(node.key): node for path in sorted((ROOT / directory).glob("*.txt"))
            for node in read(path) if node.key and node.is_block}


def child(tree, key):
    return next((item for item in tree[2] if item[0] == key), None)


def tree_walk(tree):
    yield tree
    if isinstance(tree[2], list):
        for item in tree[2]:
            yield from tree_walk(item)


def repair_expected_branch(je_key, branch, tree):
    result = deepcopy(tree)
    owned_regions = {
        "swedish_sundsvall_timber": "STATE_NORRLAND", "swedish_timber_export": "STATE_NORRLAND",
        "swedish_glasriket": "STATE_GOTALAND", "swedish_gothenburg_port_expansion": "STATE_GOTALAND",
        "swedish_malmo_industrial_boom": "STATE_SCANIA", "swedish_stockholm_urban_growth": "STATE_SVEALAND",
    }
    if je_key in owned_regions and branch == "complete":
        result[2].insert(0, ["owns_entire_state_region", "=", owned_regions[je_key]])
    if je_key == "swedish_folkhemmet" and branch == "complete":
        investment = child(result, "institution_investment_level")
        assert child(investment, "institution")[2] == "institution_social_security"
        threshold = child(investment, "value")
        assert threshold == ["value", "=", "4"]
        threshold[1] = ">="
    if je_key == "denmark_return_of_danish_dominance" and branch == "fail":
        gate = child(result, "custom_tooltip")
        flag = next(item for item in gate[2] if item[0] == "NOT" and child(item, "has_variable"))
        assert child(flag, "has_variable")[2] == "is_in_holstein_war"
        flag[:] = ["ttb_uprising_over", "=", "yes"]
        holstein = child(gate, "c:HOL")
        holstein[1] = "?="
        child(child(holstein, "NOT"), "is_subject_of")[2] = "root"
    if je_key == "je_springtime_of_the_peoples_den" and branch == "complete":
        blockers = [item for item in result[2] if item[0] == "custom_tooltip"
                    and child(item, "text")[2] == "je_springtime_of_the_peoples_tt_1"
                    and child(item, "always")[2] == "no"]
        assert len(blockers) == 1, "The explicit upstream always=no exception must match exactly once"
        result[2].remove(blockers[0])
    if je_key == "je_springtime_of_the_peoples_den" and branch in {"on_complete", "on_fail", "on_timeout"}:
        old_event = "peoples_springtime.7" if branch == "on_complete" else "peoples_springtime.8"
        assert child(child(result, "trigger_event"), "id")[2] == old_event
        effect = "ttb_den_springtime_victory" if branch == "on_complete" else "ttb_den_springtime_defeat"
        result[2] = [[effect, "=", "yes"]]
    if je_key == "scandinavian_pan_nationalism" and branch == "on_timeout":
        for node in tree_walk(result):
            if node[0] == "set_variable" and isinstance(node[2], list) and child(node, "name")[2] == "sca_progress_var":
                child(node, "value")[2] = "scope:journal_entry.scripted_bar_progress(scandinavism_progress_bar)"
    return result


def evaluate_country_gate(node, country, existing):
    if node.key == "OR":
        return any(evaluate_country_gate(item, country, existing) for item in node.children)
    if node.key in ("AND", "country_trigger"):
        return all(evaluate_country_gate(item, country, existing) for item in node.children)
    if node.key == "exists":
        return node.scalar in existing
    if node.key == "this":
        return node.scalar == country
    raise AssertionError(f"Unexpected expression in this deliberately narrow evaluator: {node.key}")


def evaluate_state_guard(node, country, target, state_owners):
    """Evaluate only the state-selection repairs' exists/owner predicates, not game scopes."""
    if node.key in {"limit", "any_scope_state"}:
        return all(evaluate_state_guard(item, country, target, state_owners) for item in node.children)
    if node.key == "exists":
        assert node.scalar == "scope:norrland_state"
        return target in state_owners
    if node.key == "owner":
        assert node.scalar == "root"
        return target in state_owners and state_owners[target] == country
    raise AssertionError(f"Unexpected expression in this deliberately narrow evaluator: {node.key}")


class ParserSafetyTests(unittest.TestCase):
    def test_quoted_braces_comments_repeated_keys_and_operators(self):
        nodes = parse('a={ text="a # { \\"b\\" }" # ignored }\n x >= 0.5 x ?= c:SWE list={one two} }')
        entry = nodes[0]
        self.assertEqual(len(entry.all("x")), 2)
        self.assertEqual(entry.all("x")[0].op, ">=")
        self.assertEqual(entry.all("x")[1].op, "?=")
        self.assertEqual([item.scalar for item in entry.first("list").children], ["one", "two"])

    def test_damaged_scripts_are_rejected(self):
        for text in ('a = { b = yes', 'a = "unterminated', 'a = }', '}'):
            with self.subTest(text=text), self.assertRaises(ParseError):
                parse(text)

    def test_incomplete_vanilla_parsing_is_reported_as_partial(self):
        with tempfile.TemporaryDirectory() as directory:
            game = Path(directory)
            folder = game / "common/company_types"
            folder.mkdir(parents=True)
            (folder / "broken.txt").write_text("company = {", encoding="utf-8")
            result = audit(ROOT, game)
            self.assertEqual(result["vanilla_collisions"]["status"], "partial")
            self.assertTrue(any(item["code"] == "VANILLA_PARSE" for item in result["warnings"]))

    def test_missing_bar_in_a_quoted_script_value_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            mod = Path(directory)
            folder = mod / "common/scripted_values"
            folder.mkdir(parents=True)
            (folder / "example.txt").write_text('test = { value = "scope:journal_entry.scripted_bar_progress(absent_bar)" }', encoding="utf-8")
            result = audit(mod)
            self.assertTrue(any(item["code"] == "MISSING_PROGRESS_BAR" and item["message"] == "absent_bar"
                                for item in result["errors"]))

    def test_reference_collection_is_read_only_and_excludes_assets(self):
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            game = temp / "game"
            folder = game / "common/example"
            folder.mkdir(parents=True)
            original = b'example = { value = 1 }\n'
            source = folder / "example.txt"
            source.write_bytes(original)
            (folder / "example.dds").write_bytes(b"binary asset")
            archive = temp / "reference.zip"
            collect(game, archive)
            with ZipFile(archive) as result:
                self.assertIn("game/common/example/example.txt", result.namelist())
                self.assertNotIn("game/common/example/example.dds", result.namelist())
            self.assertEqual(source.read_bytes(), original)
            with self.assertRaises(FileExistsError):
                collect(game, archive)
            with self.assertRaises(ValueError):
                collect(game, game / "forbidden.zip")


class JournalEventReviewTests(unittest.TestCase):
    def review_case(self, context, call, event_type="state_event", groups=""):
        with tempfile.TemporaryDirectory() as directory:
            mod = Path(directory)
            for folder in (".metadata", "common/journal_entries", "common/journal_entry_groups", "events"):
                (mod / folder).mkdir(parents=True)
            (mod / ".metadata/metadata.json").write_text(json.dumps({
                "id": "local.journal_review_test", "supported_game_version": "1.15.*"}), encoding="utf-8")
            (mod / "common/journal_entries/test.txt").write_text(
                "test_je = { " + context + " outcome = { header = test_header effect_header = test_effect "
                "conclusion_desc = test_desc trigger = { always = yes } effect = { " + call + " } } }",
                encoding="utf-8")
            (mod / "common/journal_entry_groups/test.txt").write_text(groups, encoding="utf-8")
            (mod / "events/test.txt").write_text(
                "test_event.1 = { " + ("type = " + event_type if event_type else "") + " }", encoding="utf-8")
            report = audit(mod)
            self.assertFalse([issue for issue in report["errors"] if issue["code"] in JE_SCOPE_REVIEW_CODES])
            return [issue for issue in report["warnings"] if issue["code"] in JE_SCOPE_REVIEW_CODES]

    def test_direct_state_event_calls_report_resolved_or_unknown_context(self):
        for context, groups, expected in (
                ("context = country", "", "JE_COUNTRY_STATE_EVENT_REVIEW"),
                ("group = test_group", "test_group = { context = country }", "JE_COUNTRY_STATE_EVENT_REVIEW"),
                ("context = country group = test_group", "test_group = { context = none }", "JE_COUNTRY_STATE_EVENT_REVIEW"),
                ("group = external_group", "", "JE_EVENT_CONTEXT_REVIEW"),
                ("group = test_group", "test_group = {}", "JE_EVENT_CONTEXT_REVIEW"),
                ("", "", "JE_EVENT_CONTEXT_REVIEW")):
            for call in ("trigger_event = test_event.1", "trigger_event = { id = test_event.1 days = 5 }"):
                with self.subTest(context=context, groups=groups, call=call):
                    issues = self.review_case(context, call, groups=groups)
                    self.assertEqual([issue["code"] for issue in issues], [expected])
                    self.assertEqual(issues[0]["path"], "common/journal_entries/test.txt")
                    self.assertGreater(issues[0]["line"], 0)
                    self.assertIn("test_je", issues[0]["message"])
                    self.assertIn("test_event.1", issues[0]["message"])
                    self.assertIn("Source review", issues[0]["message"])

    def test_direct_call_review_does_not_invent_context_or_descend_into_state_scopes(self):
        cases = [
            ("context = none", "trigger_event = test_event.1", "state_event", ""),
            ("context = none group = test_group", "trigger_event = test_event.1", "state_event",
             "test_group = { context = country }"),
            ("group = test_group", "trigger_event = test_event.1", "state_event", "test_group = { context = none }"),
            ("context = state", "trigger_event = test_event.1", "state_event", ""),
            ("context = country", "trigger_event = test_event.1", "country_event", ""),
            ("context = country", "trigger_event = test_event.1", None, ""),
            ("context = country", "trigger_event = external_event.1", "state_event", ""),
            ("context = country", "trigger_event = var:chosen_event", "state_event", ""),
            ("context = country", "s:STATE_NORRLAND = { random_scope_state = { trigger_event = test_event.1 } }", "state_event", ""),
            ("context = country", "scope:chosen_state = { trigger_event = { id = test_event.1 } }", "state_event", ""),
        ]
        for context, call, event_type, groups in cases:
            with self.subTest(context=context, call=call, event_type=event_type, groups=groups):
                self.assertEqual(self.review_case(context, call, event_type, groups), [])


class MigrationTests(unittest.TestCase):
    def test_static_contracts(self):
        report = audit(ROOT)
        self.assertEqual(report["errors"], [])
        self.assertFalse(report["vanilla_collisions"]["checked"])
        self.assertEqual(report["inventory"]["journal_entries"], 32)
        self.assertEqual(report["inventory"]["outcomes"], 44)
        scope_reviews = [issue for issue in report["warnings"] if issue["code"] in JE_SCOPE_REVIEW_CODES]
        self.assertEqual(scope_reviews, [])

    def test_upstream_objects_preserved(self):
        for directory, old_ids in UPSTREAM["object_ids"].items():
            current = set(definitions(directory))
            expected = set(old_ids)
            if directory == "events":
                expected -= {"peoples_springtime_den.2", "peoples_springtime_den.6"}
                expected.add("norway_flavor.12")
                expected.update(f"ttb_jernkontoret.{number}" for number in range(1, 5))
            with self.subTest(directory=directory):
                self.assertEqual(current, expected)

    def test_every_legacy_je_branch_preserved_except_recorded_fixes(self):
        current = definitions("common/journal_entries")
        self.assertEqual(set(current), set(UPSTREAM["journal_entries"]) | {"ttb_jernkontoret"})
        checked = 0
        for key, source in UPSTREAM["journal_entries"].items():
            if key == "denmark_rise_of_holstein_nationalism":
                # Redesigned for the joint uprising; its outcomes are checked below.
                continue
            old = source["tree"]
            new = current[key]
            outcomes = {}
            for outcome in new.all("outcome"):
                flags_node = outcome.first("flags")
                flags = {item.scalar for item in flags_node.children} if flags_node else set()
                branch = ("on_timeout" if "timeout" in flags else "invalid" if "invalid_outcome" in flags
                          else "complete" if outcome.get("header") == "je_standard_completion_header" else "fail")
                self.assertEqual(flags, {"complete": set(), "fail": {"fails_subgoal"},
                                         "invalid": {"hidden", "invalid_outcome"}, "on_timeout": {"timeout"}}[branch], key)
                self.assertNotIn(branch, outcomes, key)
                outcomes[branch] = outcome
            self.assertEqual(list(outcomes), [item[0] for item in old[2]
                                             if item[0] in {"complete", "fail", "invalid", "on_timeout"}], key)
            for branch, effect_key in (("complete", "on_complete"), ("fail", "on_fail"),
                                       ("invalid", "on_invalid"), ("on_timeout", "on_timeout")):
                trigger = child(old, branch)
                if trigger is None:
                    self.assertNotIn(branch, outcomes, key)
                    continue
                checked += 1
                outcome = outcomes[branch]
                with self.subTest(entry=key, branch=branch):
                    if branch != "on_timeout":
                        expected_trigger = repair_expected_branch(key, branch, trigger)[2]
                        self.assertEqual(normalized(outcome.first("trigger"))[2], expected_trigger)
                    original_effect = child(old, effect_key)
                    expected_effect = repair_expected_branch(key, effect_key, original_effect)[2] if original_effect else []
                    self.assertEqual(normalized(outcome.first("effect"))[2], expected_effect)
        self.assertEqual(checked, 39)

    def test_other_je_fields_and_deadlines_preserved(self):
        localization = (ROOT / "localization/english/ttb_port_journal_l_english.yml").read_text(encoding="utf-8-sig")
        branch_fields = {"complete", "on_complete", "fail", "on_fail", "invalid", "on_invalid", "on_timeout"}
        current = definitions("common/journal_entries")
        for key, source in UPSTREAM["journal_entries"].items():
            expected = deepcopy([item for item in source["tree"][2] if item[0] not in branch_fields])
            if key == "denmark_rise_of_holstein_nationalism":
                continue
            if key == "swedish_timber_export":
                gate = next(item for item in expected if item[0] == "is_shown_when_inactive")
                self.assertEqual(gate[2], [], "The explicit upstream automatic-activation repair must match an empty gate")
                gate[2] = [["always", "=", "no"]]
            if key in {"swedish_sundsvall_timber", "swedish_timber_export"}:
                self.assertFalse(any(item[0] == "context" for item in expected))
                group_index = next(index for index, item in enumerate(expected) if item[0] == "group")
                expected.insert(group_index + 1, ["context", "=", "country"])
            description = current[key].all("activation_description")
            self.assertEqual(len(description), 1, key)
            tooltip = description[0].get("custom_tooltip")
            self.assertTrue(tooltip and tooltip.startswith("ttb_je_"), key)
            self.assertEqual(localization.count(f' {tooltip}: "'), 1, key)
            actual = [normalized(item) for item in current[key].children
                      if item.key not in {"outcome", "activation_description"}]
            with self.subTest(entry=key):
                self.assertEqual(actual, expected)

    def test_all_progress_arithmetic_preserved(self):
        current = definitions("common/scripted_progress_bars")
        presentation = {"double_sided_bad", "progress_texture", "background_texture", "glow_texture", "glow_line_texture", "marker"}
        self.assertEqual(set(current), set(UPSTREAM["progress_bars"]))
        for key, source in UPSTREAM["progress_bars"].items():
            expected = [item for item in source[2] if item[0] not in presentation]
            actual = [normalized(item) for item in current[key].children if item.key not in presentation]
            with self.subTest(bar=key):
                self.assertEqual(actual, expected)


class RuntimeCompatibilityTests(unittest.TestCase):
    def test_iceland_comparison_is_optional_and_keeps_weight(self):
        weight = definitions("common/ai_strategies")["ai_strategy_unify_scandinavia"].first("weight")
        matches = [n for n in weight.all("if") if n.first("limit").first("c:ICL")]
        self.assertEqual(len(matches), 1)
        self.assertEqual(normalized(matches[0].first("limit").first("c:ICL")), ["c:ICL", "?=", "THIS"])
        self.assertEqual(matches[0].get("add"), "-25")

    def test_nordic_ideology_uses_role_and_movement_scopes(self):
        ideology = definitions("common/ideologies")["ideology_nordic_pan_nationalist"]
        for role in ["interest_group_leader_weight", "non_interest_group_leader_weight"]:
            weight = ideology.first(role)
            self.assertEqual(weight.get("value"), "100")
            limits = [n.first("limit") for n in weight.all("if")]
            self.assertFalse(any(n.key == "scope:interest_group" for n in walk(weight.children)))
            groups = [n.first("interest_group") for n in limits if n.first("interest_group")]
            self.assertEqual(len(groups), 0 if role == "interest_group_leader_weight" else 3)
            self.assertTrue(all(n.op == "?=" for n in groups))
            trait_owner = [n.first("leader") for n in limits if n.first("leader")]
            if role == "interest_group_leader_weight":
                self.assertEqual(trait_owner[0].get("has_trait"), "romantic")
                self.assertEqual(trait_owner[0].op, "?=")
            else:
                self.assertTrue(any(n.get("has_trait") == "romantic" for n in limits))
            movements = [n for n in walk(weight.children) if n.key == "any_political_movement"]
            self.assertEqual({n.get("has_modifier") for n in movements},
                             {"promote_scandinavism", "attack_scandinavism", "failed_scandinavianism"})
            self.assertTrue(all(n.get("is_political_movement_type") == "movement_scandinavia_pan_national"
                                for n in movements))

    def test_danish_native_handoffs_and_local_journal(self):
        events = definitions("events")
        self.assertEqual(events["peoples_springtime_den.5"].first("trigger").get("has_journal_entry"),
                         "je_springtime_of_the_peoples_den")
        petition = events["peoples_springtime_den.1"]
        self.assertEqual(sum(n.key == "ttb_den_radical_petition_group" for n in walk(petition.children)), 2)
        eligible = definitions("common/scripted_triggers")["ttb_den_radical_petition_group"]
        self.assertEqual(eligible.first("leader").get("has_ideology"), "ideology:ideology_radical")
        self.assertEqual(eligible.first("NOT").get("has_modifier"), "denmark_angered_peoples_spring")
        spread = events["peoples_springtime_den.4"]
        self.assertEqual(sum(n.key == "ttb_can_receive_springtime_propagation" for n in walk(spread.children)), 2)
        self.assertIn("peoples_springtime.2", [n.get("id") for n in walk(spread.children) if n.key == "trigger_event"])
        effects = definitions("common/scripted_effects")
        for verdict, event in [("victory", "peoples_springtime.7"), ("defeat", "peoples_springtime.8")]:
            branch = effects["ttb_den_springtime_" + verdict].first("if")
            self.assertEqual(branch.first("limit").get("ttb_springtime_verdict_pending"), "yes")
            self.assertEqual(branch.first("trigger_event").get("id"), event)
            if verdict == "defeat":
                self.assertEqual(branch.get("set_variable"), "red_summer_the_revolution_vanquished")

    def test_repaired_textures_have_supported_dimensions_and_encoding(self):
        harbor = (ROOT / "gfx/event_pictures/ttb_sundsvall_harbour.dds").read_bytes()
        self.assertEqual(struct.unpack_from("<II", harbor, 12), (580, 976))
        self.assertEqual(harbor[84:88], b"DXT5")
        self.assertEqual(len(harbor), 128 + (580 // 4) * (976 // 4) * 16)
        flag = (ROOT / "gfx/interface/icons/event_icons/event_sca_flag.dds").read_bytes()
        self.assertEqual(struct.unpack_from("<II", flag, 12), (150, 150))
        self.assertEqual(flag[84:88], b"DX10")
        self.assertEqual(struct.unpack_from("<I", flag, 128)[0], 29)  # RGBA8 sRGB
        self.assertEqual(struct.unpack_from("<I", flag, 28)[0], 8)
        self.assertEqual(len(flag), 148 + sum(4 * (150 >> level) ** 2 for level in range(8)))

    def test_holstein_penalty_preserves_neutral_enactment_duration(self):
        concessions = definitions("common/static_modifiers")["denmark_concessions_to_holstein"]
        self.assertIsNone(concessions.first("country_law_enactment_time_mult"))
        self.assertAlmostEqual(1 / (1 + float(concessions.get("country_law_enactment_speed_mult"))), 1.2, places=4)


class GameplayRegressionTests(unittest.TestCase):
    def test_jernkontoret_has_one_start_and_requires_an_operating_owned_iron_mine(self):
        journal = definitions("common/journal_entries")["ttb_jernkontoret"]
        for gate in ("possible", "is_shown_when_inactive"):
            self.assertEqual(journal.first(gate).get("has_variable"), "ttb_jk_1836_commission")
        self.assertEqual(journal.first("immediate").get("remove_variable"), "ttb_jk_1836_commission")
        history = read(ROOT / "common/history/global/ttb_global.txt")[0]
        starts = [country.key for country in history.children
                  for effect in country.all("set_variable") if effect.scalar == "ttb_jk_1836_commission"]
        self.assertEqual(starts, ["c:SWE"])
        site = definitions("common/scripted_triggers")["ttb_jk_operating"]
        state = site.first("s:STATE_SVEALAND").first("any_scope_state")
        self.assertEqual(state.get("owner"), "root")
        building = state.first("any_scope_building")
        self.assertEqual(building.get("is_building_type"), "building_iron_mine")
        self.assertEqual(building.get("has_active_production_method"), "pm_condensing_engine_pump_building_iron_mine")
        self.assertEqual(normalized(building.first("occupancy")), ["occupancy", ">=", "0.50"])
        pulse = journal.first("on_monthly_pulse").first("effect").first("if")
        self.assertEqual(pulse.first("limit").get("var:ttb_jk_phase"), "5")
        self.assertEqual(pulse.first("if").first("limit").get("ttb_jk_operating"), "yes")
        self.assertEqual(pulse.first("if").first("change_variable").get("add"), "1")
        self.assertEqual(pulse.first("else").first("set_variable").get("value"), "0")
        self.assertEqual(journal.first("goal_add_value").get("value"), "6")

    def test_jernkontoret_reserves_and_foreign_host_eligibility(self):
        triggers = definitions("common/scripted_triggers")
        for gate, fee in (("ttb_jk_can_commission", "1000"), ("ttb_jk_can_fund", "2000")):
            with self.subTest(gate=gate):
                self.assertEqual(normalized(triggers[gate].first("gold_reserves")),
                                 ["gold_reserves", ">=", fee])
        host = triggers["ttb_jk_accessible_host"]
        self.assertTrue(any(block.get("has_war_with") == "root" for block in host.all("NOT")))

    def test_funded_trial_requires_six_inspections_and_grants_the_published_reward(self):
        journal = definitions("common/journal_entries")["ttb_jernkontoret"]
        outcome = journal.first("outcome")
        funded = outcome.first("trigger").first("OR").first("AND")
        self.assertEqual(funded.get("var:ttb_jk_phase"), "5")
        self.assertEqual(normalized(funded.first("var:ttb_jk_months")), ["var:ttb_jk_months", ">=", "6"])
        funded_effect = outcome.first("effect").first("if")
        state = funded_effect.first("s:STATE_SVEALAND").first("random_scope_state")
        self.assertEqual(state.first("limit").get("owner"), "root")
        award = state.first("add_modifier")
        self.assertEqual(award.get("name"), "ttb_jk_published_trials")
        self.assertEqual(award.get("months"), "12")
        bonus = definitions("common/static_modifiers")[award.get("name")]
        self.assertAlmostEqual(float(bonus.get("building_iron_mine_throughput_add")), 0.02)

    def test_closed_pump_project_short_circuits_paid_actions(self):
        triggers = definitions("common/scripted_triggers")
        for gate in ("ttb_jk_can_commission", "ttb_jk_can_fund"):
            with self.subTest(gate=gate):
                self.assertEqual(normalized(triggers[gate].children[0]),
                                 ["has_variable", "=", "ttb_jk_phase"])
                self.assertEqual(triggers[gate].children[1].key, "var:ttb_jk_phase")

    def test_jernkontoret_separates_inquiry_trial_and_already_operating_outcomes(self):
        events = definitions("events")
        offer = events["ttb_jernkontoret.1"]
        routes = [option.first("ttb_jk_start_inquiry") for option in offer.all("option")]
        self.assertEqual([route.get("PHASE") for route in routes if route], ["1", "2"])
        inquiry = definitions("common/scripted_effects")["ttb_jk_start_inquiry"].first("if")
        self.assertEqual(inquiry.get("add_treasury"), "-1000")
        self.assertEqual(inquiry.first("trigger_event").get("months"), "6")
        report = events["ttb_jernkontoret.2"].first("option").first("if")
        self.assertEqual(report.first("limit").get("var:ttb_jk_phase"), "3")
        credit = report.first("if")
        self.assertEqual(credit.first("limit").first("NOT").get("has_technology_researched"), "watertube_boiler")
        self.assertEqual(credit.first("limit").get("can_research"), "watertube_boiler")
        self.assertEqual(credit.first("add_technology_progress").get("technology"), "watertube_boiler")
        fund = definitions("common/scripted_buttons")["ttb_jk_fund"].first("effect").first("if")
        self.assertEqual(fund.first("limit").get("ttb_jk_can_fund"), "yes")
        self.assertEqual(fund.get("add_treasury"), "-2000")
        end = definitions("common/journal_entries")["ttb_jernkontoret"].first("outcome").first("effect")
        self.assertEqual(end.first("if").first("limit").get("var:ttb_jk_phase"), "5")
        self.assertEqual(end.first("else").first("trigger_event").get("id"), "ttb_jernkontoret.4")
        self.assertFalse(any(n.key == "add_modifier" for n in walk(end.first("else").children)))

    def test_timber_followup_requires_its_authored_caller_and_current_ownership(self):
        journals = definitions("common/journal_entries")
        followup = journals["swedish_timber_export"]
        predecessor = journals["swedish_sundsvall_timber"]
        self.assertEqual(predecessor.get("context"), "country")
        self.assertEqual(followup.get("context"), "country")
        self.assertEqual(normalized(predecessor.first("outcome").first("trigger").children[0]),
                         ["owns_entire_state_region", "=", "STATE_NORRLAND"])
        self.assertEqual(followup.first("is_shown_when_inactive").get("always"), "no")
        self.assertEqual(followup.first("possible").children, [])
        callers = [(key, node) for key, journal in journals.items() for node in walk(journal.children)
                   if node.key == "add_journal_entry" and node.get("type") == "swedish_timber_export"]
        self.assertEqual([key for key, _ in callers], ["swedish_sundsvall_timber"])
        preceding_effect = journals["swedish_sundsvall_timber"].first("outcome").first("effect")
        self.assertEqual(normalized(preceding_effect)[2],
                         child(UPSTREAM["journal_entries"]["swedish_sundsvall_timber"]["tree"], "on_complete")[2])
        completion = followup.first("outcome").first("trigger")
        self.assertEqual(normalized(completion.children[0]),
                         ["owns_entire_state_region", "=", "STATE_NORRLAND"])
        self.assertEqual([normalized(node) for node in completion.children[1:]],
                         child(UPSTREAM["journal_entries"]["swedish_timber_export"]["tree"], "complete")[2])

    def test_sundsvall_notification_keeps_payload_and_binds_state_to_country_recipient(self):
        event = definitions("events")["sweden_flavor.9"]
        self.assertEqual(event.get("type"), "country_event")
        payload = normalized(event)
        child(payload, "type")[2] = "state_event"
        self.assertEqual(child(payload, "trigger")[2], [["s:STATE_NORRLAND", "=", [
            ["any_scope_state", "=", [["owner", "=", "root"]]]]]])
        child(payload, "trigger")[2] = []
        selector = child(child(child(payload, "immediate"), "s:STATE_NORRLAND"), "random_scope_state")
        self.assertEqual(child(selector, "limit")[2], [["owner", "=", "root"]])
        child(selector, "limit")[2] = [["owner", "=", [["OR", "=", [
            ["this", "=", "c:SWE"], ["this", "=", "c:SCA"]]]]]]
        option = child(payload, "option")
        exists_guard = child(option, "if")
        self.assertEqual(child(exists_guard, "limit")[2], [["exists", "=", "scope:norrland_state"]])
        state_scope = child(exists_guard, "scope:norrland_state")
        owner_guard = child(state_scope, "if")
        self.assertEqual(child(owner_guard, "limit")[2], [["owner", "=", "root"]])
        self.assertEqual(len(exists_guard[2]), 2)
        self.assertEqual(len(state_scope[2]), 1)
        option[2][option[2].index(exists_guard)] = ["scope:norrland_state", "=", owner_guard[2][1:]]
        self.assertEqual(tree_sha256(payload), SUNDSVALL_EVENT_SHA256)

    def test_glasriket_and_city_rewards_follow_the_journal_owner(self):
        events = definitions("events")
        for number, region, target, modifier in (
            (8, "GOTALAND", "gotaland_state", "sweden_good_glass_quality"),
            (16, "GOTALAND", "gotaland_state", "sweden_gothenburg"),
            (17, "SCANIA", "scania_state", "sweden_malmo"),
            (18, "SVEALAND", "svea_state", "sweden_stockholm"),
        ):
            with self.subTest(event=number):
                event = events[f"sweden_flavor.{number}"]
                self.assertEqual(event.get("type"), "country_event")
                state_region = f"s:STATE_{region}"
                target_scope = f"scope:{target}"
                self.assertEqual(event.get("placement"), target_scope)
                valid = event.first("trigger").first(state_region).first("any_scope_state")
                self.assertEqual(valid.get("owner"), "root")
                selector = event.first("immediate").first(state_region).first("random_scope_state")
                self.assertEqual(selector.first("limit").get("owner"), "root")
                self.assertEqual(selector.get("save_scope_as"), target)
                option_guard = event.first("option").first("if")
                self.assertEqual(option_guard.first("limit").get("exists"), target_scope)
                state_guard = option_guard.first(target_scope).first("if")
                self.assertEqual(state_guard.first("limit").get("owner"), "root")
                reward = state_guard.first("add_modifier")
                self.assertEqual([n for n in walk(event.children) if n.key == "add_modifier"], [reward])
                expected = [["name", "=", modifier], ["years", "=", "20"]] if number == 8 else modifier
                self.assertEqual(normalized(reward)[2], expected)

    def test_swedish_flavor_country_gates_allow_each_existing_recipient(self):
        events = definitions("events")
        for event_id in SWEDISH_MONTHLY_EVENTS:
            gate = events[event_id].first("trigger").children[0]
            self.assertEqual(gate.key, "OR", event_id)
            for existing in (set(), {"c:SWE"}, {"c:SCA"}, {"c:SWE", "c:SCA"}, {"c:DEN"},
                             {"c:SWE", "c:SCA", "c:DEN", "c:FIN"}):
                for country in ("c:SWE", "c:SCA", "c:DEN", "c:FIN"):
                    expected = country in {"c:SWE", "c:SCA"} and country in existing
                    with self.subTest(event=event_id, existing=existing, country=country):
                        self.assertEqual(evaluate_country_gate(gate, country, existing), expected)

    def test_swedish_flavor_remaining_conditions_and_payloads_preserved(self):
        events = definitions("events")
        for event_id, expected_sha256 in SWEDISH_FLAVOR_PAYLOAD_SHA256.items():
            payload = normalized(events[event_id])
            trigger = child(payload, "trigger")
            with self.subTest(event=event_id):
                self.assertEqual(trigger[2][0][0], "OR")
                trigger[2].pop(0)
                if event_id == "sweden_flavor.36":
                    # Undo only AUD-08's documented ownership guards and flag
                    # relocation before comparing with the immutable payload.
                    self.assertEqual(trigger[2].pop(), ["s:STATE_NORRLAND", "=", [
                        ["any_scope_state", "=", [["owner", "=", "root"]]]]])
                    immediate = child(payload, "immediate")
                    selector = child(child(immediate, "s:STATE_NORRLAND"), "random_scope_state")
                    self.assertEqual(child(selector, "limit")[2], [["owner", "=", "root"]])
                    child(selector, "limit")[2] = [["owner", "=", [["OR", "=", [
                        ["this", "=", "c:SWE"], ["this", "=", "c:SCA"]]]]]]
                    flag_scope = child(selector, "root")
                    self.assertEqual(flag_scope[2], [["set_variable", "=", "ttb_swe_var_event_36"]])
                    selector[2].remove(flag_scope)
                    immediate[2].extend(flag_scope[2])
                    option = child(payload, "option")
                    exists_guard = child(option, "if")
                    self.assertEqual(child(exists_guard, "limit")[2], [["exists", "=", "scope:norrland_state"]])
                    state_scope = child(exists_guard, "scope:norrland_state")
                    owner_guard = child(state_scope, "if")
                    self.assertEqual(child(owner_guard, "limit")[2], [["owner", "=", "root"]])
                    self.assertEqual(len(exists_guard[2]), 2)
                    self.assertEqual(len(state_scope[2]), 1)
                    original_state_scope = ["scope:norrland_state", "=", owner_guard[2][1:]]
                    option[2][option[2].index(exists_guard)] = original_state_scope
                self.assertEqual(tree_sha256(payload), expected_sha256)

    def test_swedish_monthly_caller_preserves_culture_and_event_list(self):
        on_actions = definitions("common/on_actions")
        caller = on_actions["sweden_monthly_pulse"]
        self.assertEqual(normalized(caller.first("trigger"))[2],
                         [["country_has_primary_culture", "=", "cu:swedish"]])
        self.assertEqual(tuple(node.scalar for node in caller.first("events").children), SWEDISH_MONTHLY_EVENTS)
        self.assertEqual(normalized(on_actions["on_monthly_pulse_country"])[2],
                         [["on_actions", "=", [[None, None, "sweden_monthly_pulse"]]]])

    def test_sundsvall_fire_targets_only_the_current_recipient_and_rechecks_selection(self):
        event = definitions("events")["sweden_flavor.36"]
        region_gate = event.first("trigger").first("s:STATE_NORRLAND")
        self.assertIsNotNone(region_gate, "The fire must require a currently owned Norrland state")
        available = region_gate.first("any_scope_state")
        selector = event.first("immediate").first("s:STATE_NORRLAND").first("random_scope_state")
        selection_limit = selector.first("limit")
        self.assertEqual(selector.get("save_scope_as"), "norrland_state")
        self.assertEqual(selector.first("root").get("set_variable"), "ttb_swe_var_event_36")
        # No attempt consumes the one-time flag outside successful selection.
        flags = [node for node in walk(event.first("immediate").children) if node.key == "set_variable"]
        self.assertEqual(flags, selector.first("root").all("set_variable"))
        exists_guard = event.first("option").first("if")
        owner_guard = exists_guard.first("scope:norrland_state").first("if")
        self.assertEqual(len(exists_guard.first("limit").children), 1)
        self.assertEqual(len(owner_guard.first("limit").children), 1)

        scenarios = [({}, {"c:SWE": [], "c:SCA": []}),
                     ({"norrland": "c:SWE"}, {"c:SWE": ["norrland"], "c:SCA": []}),
                     ({"norrland": "c:SCA"}, {"c:SWE": [], "c:SCA": ["norrland"]}),
                     ({"norrland": "c:DEN"}, {"c:SWE": [], "c:SCA": []}),
                     ({"norrland": None}, {"c:SWE": [], "c:SCA": []}),
                     ({"swedish_part": "c:SWE", "scandinavian_part": "c:SCA", "other_part": "c:DEN"},
                      {"c:SWE": ["swedish_part"], "c:SCA": ["scandinavian_part"]})]
        for owners, expected in scenarios:
            for country in ("c:SWE", "c:SCA"):
                with self.subTest(country=country, owners=owners):
                    eligible = [state for state in owners if evaluate_state_guard(available, country, state, owners)]
                    selectable = [state for state in owners if evaluate_state_guard(selection_limit, country, state, owners)]
                    self.assertEqual(eligible, expected[country])
                    self.assertEqual(selectable, expected[country])

        for country in ("c:SWE", "c:SCA"):
            # The chosen state may disappear or change owner while the event is open.
            for target, current_owner, expected in (("norrland", country, True),
                                                    ("norrland", "c:DEN", False),
                                                    ("norrland", None, False),
                                                    ("missing", country, False),
                                                    (None, country, False)):
                owners = {"norrland": current_owner}
                with self.subTest(country=country, target=target, current_owner=current_owner):
                    can_apply = (evaluate_state_guard(exists_guard.first("limit"), country, target, owners)
                                 and evaluate_state_guard(owner_guard.first("limit"), country, target, owners))
                    self.assertEqual(can_apply, expected)

    def test_aland_cession_requires_current_ownership_for_all_consequences(self):
        event = definitions("events")["aland_question.7"]
        selector = event.first("immediate").first("s:STATE_ALAND").first("random_scope_state")
        self.assertEqual(selector.first("limit").get("owner"), "root")
        self.assertEqual(selector.get("save_scope_as"), "aland_scope")
        condition = "ttb_can_cede_aland_to_sweden"
        guard = definitions("common/scripted_triggers")[condition]
        self.assertEqual({node.scalar for node in guard.all("exists")}, {"c:SWE", "scope:aland_scope"})
        self.assertEqual(guard.first("scope:aland_scope").get("owner"), "root")
        option = next(node for node in event.all("option") if node.get("name") == "aland_question.7.c")
        self.assertEqual({node.key for node in option.children}, {"name", "trigger", "if"})
        self.assertEqual(option.first("trigger").get(condition), "yes")
        effects = option.first("if")
        self.assertEqual(effects.first("limit").get(condition), "yes")
        self.assertEqual(effects.first("scope:aland_scope").get("set_state_owner"), "c:SWE")
        sweden = effects.first("c:SWE")
        self.assertEqual(sweden.first("change_relations").get("value"), "50")
        self.assertEqual(sweden.first("trigger_event").get("id"), "aland_question.11")

    def test_consular_acceptance_and_rejection_have_distinct_consequences(self):
        events = definitions("events")
        options = events["sweden_crown.11"].all("option")
        reject = next(item for item in options if item.get("name") == "sweden_crown.11.a")
        accept = next(item for item in options if item.get("name") == "sweden_crown.11.b")
        self.assertEqual([n.get("id") for n in walk(reject.children) if n.key == "trigger_event"], ["norway_flavor.5"])
        self.assertEqual([n.get("id") for n in walk(accept.children) if n.key == "trigger_event"], ["norway_flavor.12"])
        self.assertIn("ttb_norway_consular_demands_rejected", [n.scalar for n in walk(accept.children) if n.key == "remove_variable"])
        notification = events["norway_flavor.12"]
        self.assertIsNone(notification.first("immediate"))
        self.assertEqual({n.key for n in notification.all("option")[0].children}, {"name", "default_option"})

    def test_unification_choice_activates_the_journal_through_its_existing_gate(self):
        event = definitions("events")["scandinavia_flavor.2"]
        military, cultural = event.all("option")
        journal = definitions("common/journal_entries")["je_form_scandinavia"]
        flag = journal.first("possible").first("custom_tooltip").get("has_variable")
        self.assertEqual(military.get("set_variable"), flag)
        self.assertIsNone(cultural.first("set_variable"))
        self.assertFalse(any(node.key == "add_journal_entry" for node in walk(event.children)))
        award = next(block for block in military.all("if") if block.first("add_technology_progress"))
        self.assertEqual(award.first("limit").get("can_research"), "pan-nationalism")
        self.assertEqual(award.first("add_technology_progress").get("technology"), "pan-nationalism")
        self.assertEqual(award.first("add_technology_progress").get("progress"), "500")

    def test_scandinavism_reward_boundaries(self):
        event = definitions("events")["scandinavia_flavor.2"]
        expected = {0: 0.5, 199: 0.5, 200: 0.5, 249: 0.5, 250: 1.0, 299: 1.0, 300: 1.5, 350: 1.5}
        for option in event.all("option"):
            for progress, multiplier in expected.items():
                actual = None
                for branch in option.children:
                    if not branch.first("add_modifier"):
                        continue
                    condition = branch.first("limit")
                    if condition is None or progress >= float(condition.first("var:sca_progress_var").scalar):
                        actual = float(branch.first("add_modifier").get("multiplier"))
                        break
                with self.subTest(option=option.get("name"), progress=progress):
                    self.assertEqual(actual, multiplier)

    def test_character_eligibility_all_country_combinations(self):
        characters = definitions("common/character_templates")
        for name in ("swe_andré_oscar_wallenberg_template", "swe_hjalmar_branting_template"):
            gate = characters[name].first("interest_group_leader_usage").first("country_trigger")
            for existing in (set(), {"c:SWE"}, {"c:SCA"}, {"c:SWE", "c:SCA"}):
                for country in ("c:SWE", "c:SCA", "c:DEN"):
                    with self.subTest(character=name, existing=existing, country=country):
                        self.assertEqual(evaluate_country_gate(gate, country, existing), country in existing)

    def test_joint_uprising_uses_only_independence_and_a_nonterritorial_counterdemand(self):
        journal = definitions("common/journal_entries")["denmark_rise_of_holstein_nationalism"]
        self.assertIsNone(journal.first("timeout"))
        self.assertEqual(journal.first("immediate").first("trigger_event").get("id"), "denmark_flavor.5")
        self.assertEqual(journal.first("is_shown_when_inactive").get("this"), "c:HOL")
        for duchy in (journal.first("possible"), journal.first("possible").first("c:SCH")):
            self.assertEqual(duchy.get("is_subject_type"), "subject_type_personal_union")
        origins = definitions("events")["denmark_flavor.5"].first("immediate")
        self.assertFalse(any(node.key == "make_independent" for node in walk(origins.children)))
        play = origins.first("c:SCH").first("create_diplomatic_play")
        self.assertEqual(play.get("target_country"), "c:DEN")
        self.assertEqual(play.first("add_initiator_backers").children[0].scalar, "c:HOL")
        self.assertEqual(definitions("common/diplomatic_plays")[play.get("type")].get("war_goal"), "independence")
        self.assertEqual([demand.get("type") for demand in play.all("add_war_goal")], ["humiliation"])
        won, lost, invalid = journal.all("outcome")
        for outcome in (won, lost, invalid):
            self.assertEqual(outcome.first("trigger").get("ttb_uprising_over"), "yes")
        self.assertEqual(won.get("conclusion_desc"), "ttb_duchies_united")
        self.assertEqual(lost.get("conclusion_desc"), "ttb_duchies_under_crown")
        self.assertEqual(invalid.first("effect").children, [])
        self.assertEqual(won.first("trigger").first("c:SCH").get("is_subject"), "no")
        self.assertEqual(lost.first("trigger").first("c:SCH").get("is_subject_of"), "c:DEN")
        self.assertEqual(lost.first("trigger").get("is_subject_of"), "c:DEN")
        self.assertFalse(any(node.key in {"annex", "annex_with_incorporation", "create_diplomatic_pact"}
                             for node in walk(lost.first("effect").children)))
        player_route = won.first("effect").first("if")
        self.assertEqual(player_route.first("limit").first("c:SCH").get("is_player"), "yes")
        self.assertEqual(player_route.first("c:SCH").first("ttb_unite_duchies").get("OTHER"), "HOL")
        self.assertEqual(won.first("effect").first("else").first("ttb_unite_duchies").get("OTHER"), "SCH")

        merger = definitions("common/scripted_effects")["ttb_unite_duchies"]
        self.assertEqual(merger.get("annex_with_incorporation"), "c:$OTHER$")
        self.assertEqual(merger.get("change_tag"), "SHL")

    def test_installed_schema_for_law_and_ai_scores(self):
        law = definitions("common/laws")["law_riksdag_of_the_estates"]
        self.assertEqual(law.first("can_enact").get("country_has_primary_culture"), "cu:swedish")
        strategy = definitions("common/ai_strategies")["ai_strategy_unify_scandinavia"]
        for goal, points in (("befriend", "200"), ("dominate", "300"), ("conquer", "300")):
            score = strategy.first("secret_goal_scores").first(goal).first("score")
            self.assertEqual(score.get("value"), "0")
            self.assertEqual(score.first("if").get("add"), points)

    def test_company_ai_targets_its_actual_establishment_building(self):
        company = definitions("common/company_types")["ttb_company_mo_och_domsjo_ab"]
        target = company.first("ai_construction_targets").first("building_logging_camp")
        self.assertEqual(target.get("level"), "5")
        self.assertEqual(target.first("state_trigger").get("state_region"), "s:STATE_NORRLAND")
        possible_values = [n.scalar for n in walk(company.first("possible").children)]
        self.assertIn("building_logging_camp", possible_values)

    def test_movement_schema_keeps_thresholds_and_target(self):
        movement = definitions("common/political_movements")["movement_scandinavia_pan_national"]
        for mode in ("revolution", "secession"):
            checks = [n for n in walk(movement.first(mode).children) if n.key == "primary_cultures_percent_state"]
            self.assertEqual([n.first("value").scalar for n in checks], ["0.05", "0.75", "0.5", "0.25", "0.1"])
            self.assertTrue(all(n.get("target_country") == "owner" and n.first("value").op == ">=" for n in checks))

    def test_state_political_effects_stay_in_the_intended_states(self):
        events = definitions("events")
        for event, scope, expected in (("finland_flavor.3", "scope:the_conflict_state", ("add_radicals_in_state", "add_radicals_in_state")),
                                        ("sweden_flavor.20", "scope:svea_state", ("add_loyalists_in_state", "add_radicals_in_state"))):
            for option, effect in zip(events[event].all("option"), expected):
                state = option.first(scope)
                self.assertIsNotNone(state.first(effect))
                self.assertIsNone(state.first("add_radicals"))
                self.assertIsNone(state.first("add_loyalists"))

    def test_union_buttons_require_the_relevant_overlord(self):
        buttons = definitions("common/scripted_buttons")
        for key in ("ttb_nor_union_consular_button", "ttb_nor_union_flag_button", "ttb_nor_union_storting_call_button"):
            possible = buttons[key].first("possible")
            self.assertEqual(possible.get("exists"), "c:SWE")
            self.assertEqual(possible.get("is_subject_of"), "c:SWE")


if __name__ == "__main__":
    unittest.main()
