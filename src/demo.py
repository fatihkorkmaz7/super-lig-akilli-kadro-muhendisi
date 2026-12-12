"""Anahtarsız kabul demosu. Model yanıtları kontrollüdür, MCP çağrıları gerçektir."""

import json

from agent import RULES, Agent, call_mcp_tool, connect_mcp


RULE_QUESTION = "Oyunun kuralları neler?"
SEARCH_QUESTION = "En az 70 reytingli üç sağ bek öner."
DIRECT_TRANSFER = "Sağ bek olarak Fıratcan Üzüm'ü al."
ALTERNATIVE_TRANSFER = "Sağ bekimi değiştir. Yeni oyuncu en az 70 reytingli olsun ve bütçeyi aşmasın."
UNKNOWN_PLAYER = "Olmayan Örnek Oyuncu hakkında bilgi ver."


class DemoModel:
    async def complete(self, messages: list[dict], tools: list[dict], *, required: bool = False) -> dict:
        request_index = max(i for i, m in enumerate(messages) if m["role"] == "user")
        request = messages[request_index]["content"]
        trace = messages[request_index + 1:]
        observations = [json.loads(m["content"]) for m in trace if m["role"] == "tool"]
        previous_calls = [call for m in trace for call in m.get("tool_calls", [])]
        last_tool = previous_calls[-1]["function"]["name"] if previous_calls else None

        def call(name: str, **arguments: object) -> dict:
            if name not in {t["function"]["name"] for t in tools}:
                raise AssertionError(f"MCP aracı keşfedilemedi: {name}")
            return {"role": "assistant", "tool_calls": [{"id": f"demo-{len(previous_calls) + 1}", "type": "function",
                    "function": {"name": name, "arguments": json.dumps(arguments, ensure_ascii=False)}}]}

        def final(text: str) -> dict:
            return {"role": "assistant", "content": text}

        if request == RULE_QUESTION:
            return final(RULES)
        if request == UNKNOWN_PLAYER:
            if not observations:
                return call("get_player_details", query="Olmayan Örnek Oyuncu")
            return final(observations[-1]["hata"]["açıklama"])
        if request == SEARCH_QUESTION:
            if not observations:
                return call("search_players", position="Sağ bek", min_rating=70, limit=3)
            names = ", ".join(p["ad"] for p in observations[-1]["adaylar"])
            return final(f"Sağ bek önerilerim: {names}.")
        if request == DIRECT_TRANSFER:
            if not observations:
                return call("get_player_details", query="Fıratcan Üzüm")
            latest = observations[-1]
            if last_tool == "get_player_details":
                return call("evaluate_squad_challenge", change={"slot": "SGB", "player_id": latest["oyuncu"]["player_id"]})
            if last_tool == "evaluate_squad_challenge":
                args = json.loads(previous_calls[-1]["function"]["arguments"])
                return call("update_game_state", change=args["change"], expected_revision=latest["kadro"]["revizyon"])
            player = latest["kadro"]["yuvalar"]["SGB"]
            return final(f"{player['ad']} sağ bek yuvasına kaydedildi.")

        if not observations:
            return call("search_players", position="Sağ bek", min_rating=70, limit=1)
        latest = observations[-1]
        if last_tool in ("search_players", "find_alternatives"):
            candidates = latest.get("adaylar", [])
            if not candidates:
                return final("İstenen koşulları karşılayan bir oyuncu bulunamadı.")
            return call("evaluate_squad_challenge", change={"slot": "SGB", "player_id": candidates[0]["player_id"],
                                                           "min_candidate_rating": 70})
        if last_tool == "evaluate_squad_challenge":
            if latest["başarılı"]:
                args = json.loads(previous_calls[-1]["function"]["arguments"])
                return call("update_game_state", change=args["change"], expected_revision=latest["kadro"]["revizyon"])
            if not any(c["function"]["name"] == "find_alternatives" for c in previous_calls):
                rejected = ", ".join(v["açıklama"] for v in latest["engeller"])
                print(f"Karar: {rejected} Değişim bütçesine göre alternatif aranıyor.")
                return call("find_alternatives", slot="SGB", min_rating=70, limit=3)
            return final("Hamle uygulanamadı: " + ", ".join(v["açıklama"] for v in latest["engeller"]))
        if latest["başarılı"]:
            player = latest["kadro"]["yuvalar"]["SGB"]
            remaining = latest["kadro"]["kalan_eur"]
            return final(f"{player['ad']} sağ bek yuvasına kaydedildi. Kalan bütçe {remaining:,} €.")
        return final("Hamle kaydedilemedi.")


async def run_demo() -> None:
    print("Kontrollü demo · Model yanıtları benzetilir, beş araç gerçek MCP üzerinden çalışır.")
    async with connect_mcp() as (session, tools):
        observed = []

        async def track(name, arguments):
            result = await call_mcp_tool(session, name, arguments)
            observed.append((name, result))
            return result

        agent = Agent(session, DemoModel(), tools, tool_runner=track)
        print("Keşfedilen araçlar: " + ", ".join(t["function"]["name"] for t in tools))
        scenarios = (
            (RULE_QUESTION, []),
            (SEARCH_QUESTION, ["search_players"]),
            (DIRECT_TRANSFER, ["get_player_details", "evaluate_squad_challenge", "update_game_state"]),
            (ALTERNATIVE_TRANSFER, ["search_players", "evaluate_squad_challenge", "find_alternatives",
                                    "evaluate_squad_challenge", "update_game_state"]),
            (UNKNOWN_PLAYER, ["get_player_details"]),
        )
        for request, expected in scenarios:
            print(f"\nSen: {request}")
            observed.clear()
            print(f"Ajan: {await agent.ask(request)}")
            called = [name for name, _ in observed]
            results = [result for _, result in observed]
            assert called == expected, (request, called)
            if request == DIRECT_TRANSFER:
                assert results[-1]["kadro"]["yuvalar"]["SGB"]["ad"] == "Fıratcan Üzüm"
            if request == ALTERNATIVE_TRANSFER:
                assert results[1]["engeller"][0]["kod"] == "BÜTÇE_AŞIMI"
                assert results[-1]["başarılı"] and agent.state["kalan_eur"] >= 0
                assert results[-1]["kadro"]["yuvalar"]["SGB"]["reyting"] >= 70
            if request == UNKNOWN_PLAYER:
                assert results[-1]["hata"]["kod"] == "OYUNCU_BULUNAMADI"
        print("\n5/5 senaryo doğrulandı.")
