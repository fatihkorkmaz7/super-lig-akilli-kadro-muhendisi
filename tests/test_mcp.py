import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from agent import Agent, call_mcp_tool, connect_mcp
from demo import run_demo


class MCPTests(unittest.IsolatedAsyncioTestCase):
    async def test_demo(self):
        with redirect_stdout(io.StringIO()):
            await run_demo()

    async def test_named_transfer_routes_through_llm_and_uses_mcp_state(self):
        class ScriptedTransferModel:
            def __init__(self):
                self.turns = 0

            async def complete(self, messages, tools, *, required=False):
                self.turns += 1
                tool_messages = [m for m in messages if m["role"] == "tool"]
                if not tool_messages:
                    self.assert_required = required
                    return {"role": "assistant", "tool_calls": [{
                        "id": "c1", "type": "function",
                        "function": {"name": "get_player_details", "arguments": json.dumps({"query": "Lukaku"})},
                    }]}
                last = json.loads(tool_messages[-1]["content"])
                if len(tool_messages) == 1:
                    player = last["oyuncu"]
                    return {"role": "assistant", "tool_calls": [{
                        "id": "c2", "type": "function",
                        "function": {"name": "evaluate_squad_challenge", "arguments": json.dumps({
                            "change": {"slot": "SF", "player_id": player["player_id"]},
                        })},
                    }]}
                if len(tool_messages) == 2 and last["başarılı"]:
                    player_id = last["kadro"]["yuvalar"]["SF"]["player_id"]
                    return {"role": "assistant", "tool_calls": [{
                        "id": "c3", "type": "function",
                        "function": {"name": "update_game_state", "arguments": json.dumps({
                            "change": {"slot": "SF", "player_id": player_id},
                            "expected_revision": last["kadro"]["revizyon"],
                        })},
                    }]}
                if not last["başarılı"]:
                    shortfall = last["engeller"][0]["aşım_eur"]
                    return {"role": "assistant", "content": f"Romelu Lukaku bütçeyi aşıyor, {shortfall} € daha gerekiyor."}
                return {"role": "assistant", "content": "Romelu Lukaku santrafora eklendi."}

        for budget, signed in ((2_550_000, False), (6_000_000, True)):
            with self.subTest(budget=budget):
                async with connect_mcp(budget, empty=True) as (session, tools):
                    model = ScriptedTransferModel()
                    agent = Agent(session, model, tools, trace=False)
                    answer = await agent.ask("Peki santrafor için Lukaku istiyorum")
                    self.assertTrue(model.assert_required)
                    self.assertGreaterEqual(model.turns, 3)
                    self.assertIn("Romelu Lukaku", answer)
                    state = (await call_mcp_tool(session, "evaluate_squad_challenge", {}))["kadro"]
                    self.assertEqual(state["yuvalar"]["SF"].get("ad"), "Romelu Lukaku" if signed else None)

    async def test_named_availability_question_requires_mcp_and_stays_read_only(self):
        class ScriptedPreviewModel:
            def __init__(self):
                self.required_flags = []

            async def complete(self, messages, tools, *, required=False):
                self.required_flags.append(required)
                tool_messages = [m for m in messages if m["role"] == "tool"]
                if not tool_messages:
                    return {"role": "assistant", "tool_calls": [{
                        "id": "p1", "type": "function",
                        "function": {"name": "get_player_details", "arguments": json.dumps({"query": "Vlahovic"})},
                    }]}
                last = json.loads(tool_messages[-1]["content"])
                if len(tool_messages) == 1:
                    player = last["oyuncu"]
                    return {"role": "assistant", "tool_calls": [{
                        "id": "p2", "type": "function",
                        "function": {"name": "evaluate_squad_challenge", "arguments": json.dumps({
                            "change": {"slot": "SF", "player_id": player["player_id"]},
                        })},
                    }]}
                return {"role": "assistant", "content": "Dušan Vlahović sakatlık bildirimi nedeniyle alınamıyor."}

        async with connect_mcp(100_000_000, empty=True, min_rating=70) as (session, tools):
            calls = []

            async def track(name, arguments):
                calls.append(name)
                return await call_mcp_tool(session, name, arguments)

            model = ScriptedPreviewModel()
            agent = Agent(session, model, tools, trace=False, tool_runner=track)
            before = (await call_mcp_tool(session, "evaluate_squad_challenge", {}))["kadro"]
            answer = await agent.ask("Santrafor'a Dusan Vlahovic alabilir miyiz ?")
            self.assertTrue(model.required_flags[0])
            self.assertIn("Vlahović", answer)
            self.assertEqual(calls, ["get_player_details", "evaluate_squad_challenge"])
            self.assertNotIn("update_game_state", calls)
            self.assertEqual((await call_mcp_tool(session, "evaluate_squad_challenge", {}))["kadro"], before)

    async def test_named_player_lookup_includes_players_outside_challenge(self):
        async with connect_mcp(2_550_000, empty=True) as (session, _):
            details = await call_mcp_tool(session, "get_player_details", {"query": "Osimhen’i"})
            self.assertTrue(details["başarılı"])
            player = details["oyuncu"]
            self.assertEqual(player["ad"], "Victor Osimhen")
            self.assertEqual(player["fiyat_eur"], 65_000_000)
            self.assertIn("Sakatlık bildirildi", player["uygunluk_engelleri"])

            named = await call_mcp_tool(session, "search_players", {"name": "Osimhen'i"})
            self.assertEqual(named["adaylar"][0]["player_id"], player["player_id"])
            filtered = await call_mcp_tool(session, "search_players", {"name": "Osimhen", "eligible_only": True})
            self.assertEqual(filtered["adaylar"], [])
            self.assertEqual(filtered["filtre_dışı_eşleşmeler"][0]["ad"], "Victor Osimhen")

            change = {"slot": "SF", "player_id": player["player_id"]}
            preview = await call_mcp_tool(session, "evaluate_squad_challenge", {"change": change})
            self.assertEqual({item["kod"] for item in preview["engeller"]}, {"OYUNCU_UYGUN_DEĞİL", "BÜTÇE_AŞIMI"})
            self.assertNotIn("player_id", preview["kadro"]["yuvalar"]["SF"])

    async def test_negative_player_question_cannot_bypass_mcp(self):
        class ModelWithoutEvidence:
            def __init__(self):
                self.prompts = []

            async def complete(self, messages, tools, *, required=False):
                self.prompts.append(messages[0]["content"])
                return {"role": "assistant", "content": "Osimhen 84 reytingli ve fiyatı 25.000.000 €."}

        async with connect_mcp(30_000_000, empty=True) as (session, tools):
            calls = []
            decisions = []

            async def track(name, arguments):
                calls.append(name)
                return await call_mcp_tool(session, name, arguments)

            async def record_decision(text):
                decisions.append(text)

            model = ModelWithoutEvidence()
            agent = Agent(session, model, tools, trace=False, tool_runner=track, on_decision=record_decision)
            answer = await agent.ask("Osimhen'i alamaz mıyım ?")
            self.assertEqual(answer, "Bu soru için MCP’den doğrulanmış veri alınamadı.")
            self.assertEqual(len(model.prompts), 2)
            self.assertEqual(calls, [])

            model.prompts.clear()
            decisions.clear()
            answer = await agent.ask("Bu kadroda neden Osimhen'i alamıyorum, bir bakar mısın?")
            self.assertEqual(answer, "Bu soru için MCP’den doğrulanmış veri alınamadı.")
            self.assertEqual(len(model.prompts), 2)
            self.assertIn("Metin yanıtı yerine şu araçlardan uygun olanı çağır: get_player_details.", model.prompts[-1])
            self.assertEqual(len(decisions), 1)

    async def test_rejected_changes_do_not_modify_the_squad(self):
        async with connect_mcp() as (session, _):
            async def call(name, **arguments):
                result = await session.call_tool(name, arguments)
                self.assertFalse(result.isError)
                if result.structuredContent is not None:
                    return result.structuredContent
                return json.loads(next(part.text for part in result.content if part.type == "text"))

            state = (await call("evaluate_squad_challenge"))["kadro"]
            player = (await call("get_player_details", query="Luis Pérez"))["oyuncu"]
            change = {"slot": "SGB", "player_id": player["player_id"], "min_candidate_rating": 70}
            revision = state["revizyon"]

            unchecked = await call("update_game_state", change=change, expected_revision=revision)
            self.assertEqual(unchecked["engeller"][0]["kod"], "ÖNİZLEME_GEREKLİ")
            self.assertEqual(unchecked["kadro"], state)

            preview = await call("evaluate_squad_challenge", change=change)
            self.assertTrue(preview["başarılı"])
            wrong_slot = await call("update_game_state", change={**change, "slot": "SLB"}, expected_revision=revision)
            self.assertEqual(wrong_slot["engeller"][0]["kod"], "ÖNİZLEME_GEREKLİ")
            self.assertEqual(wrong_slot["kadro"], state)

            committed = await call("update_game_state", change=change, expected_revision=revision)
            self.assertTrue(committed["başarılı"])
            persisted = (await call("evaluate_squad_challenge"))["kadro"]
            stale = await call("update_game_state", change=change, expected_revision=revision)
            self.assertEqual(stale["engeller"][0]["kod"], "GÜNCEL_OLMAYAN_REVİZYON")
            self.assertEqual(stale["kadro"], persisted)

            impossible = await call("find_alternatives", slot="SGB", max_price_eur=1, min_rating=99)
            self.assertEqual(impossible["adaylar"], [])
            cheapest = await call("find_alternatives", slot="6-1", order="fiyat", limit=2)
            self.assertTrue(cheapest["başarılı"])
            self.assertLessEqual(cheapest["adaylar"][0]["fiyat_eur"], cheapest["adaylar"][1]["fiyat_eur"])
            self.assertLessEqual(cheapest["adaylar"][0]["fiyat_eur"], 200_000)
            for alias, expected in (("SF", "Santrafor"), ("Forvet", "Santrafor"), ("GK", "Kaleci"), ("CDM", "6 numara"), ("SLK", "Sol kanat")):
                by_alias = await call("search_players", position=alias, order="fiyat", limit=1)
                self.assertEqual(by_alias["adaylar"][0]["mevki"], expected)
            rejected = await call("evaluate_squad_challenge", change={"budget_eur": 1})
            self.assertEqual(rejected["engeller"][0]["kod"], "BÜTÇE_AŞIMI")
            self.assertEqual((await call("evaluate_squad_challenge"))["kadro"], persisted)

    async def test_dynamic_tool_selection_and_no_tool_rule_question(self):
        class RecordingModel:
            def __init__(self):
                self.calls = []

            async def complete(self, messages, tools, *, required=False):
                self.calls.append((required, [t["function"]["name"] for t in tools]))
                return {"role": "assistant", "content": "4-2-3-1 dizilişinde 11 yuva vardır."}

        async with connect_mcp(25_500_000, empty=True) as (session, tools):
            all_tool_names = [t["function"]["name"] for t in tools]
            model = RecordingModel()
            agent = Agent(session, model, tools, trace=False)

            # 1) Pure rules / general football questions -> no tool required, answers directly.
            for general_q in (
                "Oyun kuralları neler?",
                '"Santrafor" ne demektir ?',
                "4-2-3-1 dizilişinde, santrafor nasıl bir özelliğe sahip olmalıdır ?",
                "Sol bek futbolda neden önemlidir?",
            ):
                rule_reply = await agent.ask(general_q)
                self.assertIn("4-2-3-1", rule_reply)
                self.assertEqual(model.calls[-1], (False, all_tool_names))

            # 2) Position/rating query with typo ("km") -> MCP required, ALL tools passed for dynamic selection.
            model.calls.clear()
            reply = await agent.ask("Santrafor için reytingi en yüksek futbolcu km ?")
            self.assertEqual(reply, "Bu soru için MCP’den doğrulanmış veri alınamadı.")
            self.assertEqual(len(model.calls), 2)
            self.assertTrue(all(req and names == all_tool_names for req, names in model.calls))

            # 3) Natural Turkish transfer phrasing ("ismini") -> routes to LLM with MCP required, not naive regex fail.
            model.calls.clear()
            reply = await agent.ask("Vedat Muriqi ismini transfer edelim.")
            self.assertEqual(reply, "Bu soru için MCP’den doğrulanmış veri alınamadı.")
            self.assertEqual(len(model.calls), 2)
            self.assertTrue(all(req and names == all_tool_names for req, names in model.calls))

    async def test_mixed_squad_and_rule_change_is_rejected(self):
        async with connect_mcp(2_550_000, empty=False) as (session, _):
            before = (await call_mcp_tool(session, "evaluate_squad_challenge", {}))["kadro"]
            player = (await call_mcp_tool(session, "get_player_details", {"query": "Luis Pérez"}))["oyuncu"]
            mixed = {"slot": "SGB", "player_id": player["player_id"], "budget_eur": 50_000_000}
            preview = await call_mcp_tool(session, "evaluate_squad_challenge", {"change": mixed})
            self.assertFalse(preview["başarılı"])
            self.assertEqual(preview["engeller"][0]["kod"], "KARMA_HAMLE")
            self.assertEqual(preview["kadro"]["bütçe_eur"], before["bütçe_eur"])
            self.assertEqual((await call_mcp_tool(session, "evaluate_squad_challenge", {}))["kadro"], before)

    async def test_search_players_supports_team_and_age_filters(self):
        async with connect_mcp() as (session, _):
            result = await call_mcp_tool(session, "search_players", {
                "team": "Galatasaray", "max_age": 25, "order": "reyting", "limit": 5,
            })
            self.assertTrue(result["başarılı"])
            self.assertTrue(result["adaylar"])
            for player in result["adaylar"]:
                self.assertIn("Galatasaray", player["takım"])
                self.assertLessEqual(player["yaş"], 25)

    async def test_action_preview_without_commit_retries_and_blocks_fake_success(self):
        class SkipCommitModel:
            def __init__(self, commit_on_retry: bool):
                self.commit_on_retry = commit_on_retry
                self.required_flags = []

            async def complete(self, messages, tools, *, required=False):
                self.required_flags.append(required)
                tool_messages = [m for m in messages if m["role"] == "tool"]
                if not tool_messages:
                    return {"role": "assistant", "tool_calls": [{
                        "id": "e1", "type": "function",
                        "function": {"name": "evaluate_squad_challenge", "arguments": json.dumps({"change": {"slot": "KL"}})},
                    }]}
                if len(tool_messages) == 1 and required and self.commit_on_retry:
                    rev = json.loads(tool_messages[-1]["content"])["kadro"]["revizyon"]
                    return {"role": "assistant", "tool_calls": [{
                        "id": "e2", "type": "function",
                        "function": {"name": "update_game_state", "arguments": json.dumps({
                            "change": {"slot": "KL"}, "expected_revision": rev,
                        })},
                    }]}
                return {"role": "assistant", "content": "Kaleci kadrodan çıkarıldı."}

        # Retry sırasında update_game_state çağrılırsa kayıt gerçekleşir.
        async with connect_mcp() as (session, tools):
            model = SkipCommitModel(commit_on_retry=True)
            agent = Agent(session, model, tools, trace=False)
            reply = await agent.ask("Kalecimi kadrodan çıkar.")
            self.assertEqual(reply, "Kaleci kadrodan çıkarıldı.")
            state = (await call_mcp_tool(session, "evaluate_squad_challenge", {}))["kadro"]
            self.assertIsNone(state["yuvalar"]["KL"].get("player_id"))

        # Retry sonrası da kaydetmezse sahte başarı metni engellenir.
        async with connect_mcp() as (session, tools):
            model = SkipCommitModel(commit_on_retry=False)
            agent = Agent(session, model, tools, trace=False)
            reply = await agent.ask("Kalecimi kadrodan çıkar.")
            self.assertIn("kaydedilmedi", reply)
            state = (await call_mcp_tool(session, "evaluate_squad_challenge", {}))["kadro"]
            self.assertIsNotNone(state["yuvalar"]["KL"].get("player_id"))

    async def test_tool_limit_requests_summary_instead_of_dropping_context(self):
        class LoopingModel:
            def __init__(self):
                self.calls = 0

            async def complete(self, messages, tools, *, required=False):
                self.calls += 1
                if "araç çağrı sınırına ulaşıldı" in messages[0]["content"]:
                    return {"role": "assistant", "content": "Elimdeki verilerle özet: sınır doldu."}
                return {"role": "assistant", "tool_calls": [{
                    "id": f"l{self.calls}", "type": "function",
                    "function": {"name": "search_players", "arguments": json.dumps({"limit": 1})},
                }]}

        async with connect_mcp() as (session, tools):
            agent = Agent(session, LoopingModel(), tools, trace=False)
            reply = await agent.ask("En iyi oyuncuları listele", tool_limit=2)
            self.assertIn("Elimdeki verilerle özet", reply)

    async def test_non_default_formation_alternatives_and_agent_context(self):
        async with connect_mcp(budget=50_000_000, empty=True, formation="5-3-2") as (session, tools):
            invalid = await call_mcp_tool(session, "find_alternatives", {"slot": "SGK", "limit": 3})
            self.assertFalse(invalid["başarılı"])
            self.assertEqual(invalid["hata"]["kod"], "GEÇERSİZ_YUVA")
            self.assertIn("5-3-2", invalid["hata"]["açıklama"])

            valid_mid = await call_mcp_tool(session, "find_alternatives", {"slot": "8-1", "limit": 3})
            self.assertTrue(valid_mid["başarılı"])
            self.assertTrue(valid_mid["adaylar"])
            self.assertTrue(all(p["mevki"] == "8 numara" for p in valid_mid["adaylar"]))

            valid_fwd = await call_mcp_tool(session, "find_alternatives", {"slot": "SF1", "limit": 3})
            self.assertTrue(valid_fwd["başarılı"])
            self.assertTrue(valid_fwd["adaylar"])

            seen_prompts = []

            class InspectModel:
                async def complete(self, messages, tools, *, required=False):
                    seen_prompts.append(messages[0]["content"])
                    return {"role": "assistant", "content": "5-3-2 dizilişinde sağ kanat yuvası yok."}

            state = (await call_mcp_tool(session, "evaluate_squad_challenge", {}))["kadro"]
            agent = Agent(session, InspectModel(), tools, trace=False)
            agent.state = {key: value for key, value in state.items() if key != "yuvalar"}
            await agent.ask("Daha ucuz sağ kanat var mı?", selected_slot="8-1")
            self.assertTrue(seen_prompts)
            self.assertIn("Aktif diziliş: 5-3-2", seen_prompts[0])
            self.assertIn("Kullanıcının sahada seçtiği yuva: 8-1 (8 numara)", seen_prompts[0])
            self.assertIn("aktif 5-3-2 dizilişinde yok", seen_prompts[0])
            self.assertNotIn("geçerli yuva kodları: SGK", seen_prompts[0])


if __name__ == "__main__":
    unittest.main()

    async def test_custom_formation_and_clear_slot(self):
        async with connect_mcp(budget=30_000_000, empty=True, formation="3-5-2") as (session, _):
            initial = await call_mcp_tool(session, "evaluate_squad_challenge", {})
            self.assertEqual(initial["kadro"]["diziliş"], "3-5-2")
            self.assertIn("STP3", initial["kadro"]["yuvalar"])

            strikers = await call_mcp_tool(session, "search_players", {"position": "Santrafor", "limit": 1})
            pid = strikers["oyuncular"][0]["player_id"]
            preview = await call_mcp_tool(session, "evaluate_squad_challenge", {"slot": "SF1", "player_id": pid})
            self.assertTrue(preview["başarılı"])

            added = await call_mcp_tool(session, "update_game_state", {
                "slot": "SF1", "player_id": pid, "expected_revision": initial["kadro"]["revizyon"],
            })
            self.assertTrue(added["başarılı"])
            self.assertEqual(added["kadro"]["yuvalar"]["SF1"]["player_id"], pid)

            cleared = await call_mcp_tool(session, "update_game_state", {
                "slot": "SF1", "player_id": "", "expected_revision": added["kadro"]["revizyon"],
            })
            self.assertTrue(cleared["başarılı"])
            self.assertNotIn("player_id", cleared["kadro"]["yuvalar"]["SF1"])
