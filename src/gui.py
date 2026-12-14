from __future__ import annotations

import asyncio
import json
import re
from contextlib import AsyncExitStack
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

import httpx
import uvicorn
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import FileResponse
from starlette.routing import Mount, Route, WebSocketRoute
from starlette.staticfiles import StaticFiles
from starlette.websockets import WebSocket, WebSocketDisconnect

from agent import Agent, EvrenModel, RULES, call_mcp_tool, connect_mcp
from evren import EvrenSettings
from game import FORMATION, FORMATIONS, normalize


WEB = Path(__file__).resolve().parent.parent / "web"
START_BUDGET = 15_000_000
POSITIONS = tuple(dict.fromkeys(role for formation in FORMATIONS.values() for role in formation.values()))
TOOL_LABELS = {
    "search_players": "Oyuncu araması",
    "get_player_details": "Oyuncu bilgileri",
    "evaluate_squad_challenge": "Kadro kontrolü",
    "find_alternatives": "Alternatif araması",
    "update_game_state": "Kadro kaydı",
}
TOOL_SOURCES = {
    "search_players": "Yerel CSV",
    "get_player_details": "Yerel CSV",
    "evaluate_squad_challenge": "Kadro ve oyun kuralları",
    "find_alternatives": "Yerel CSV ve kadro",
    "update_game_state": "Kadro durumu",
}


class ChallengeSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    budget_eur: int = Field(ge=0, le=2**53 - 1)
    min_rating: int = Field(0, ge=0, le=99)
    target_average: float = Field(0, ge=0, le=99)
    formation: str = Field("4-2-3-1")


def euros(amount: int) -> str:
    return f"{amount:,}".replace(",", ".") + " €"


def explanation(result: dict) -> str:
    items = result.get("engeller") or [result.get("hata", {})]
    return " ".join(item.get("açıklama", "") for item in items).strip() or "İşlem tamamlanamadı."


class Workspace:
    def __init__(self, socket: WebSocket, session):
        self.socket = socket
        self.session = session
        self.turn_id = 0
        self.turn_steps = 0
        self.turn_started_at = 0.0
        self.model_step = 0
        self.state: dict = {}
        self.latest_candidates: tuple[dict, list[dict]] | None = None

    def formation(self) -> dict[str, str]:
        return FORMATIONS.get((self.state or {}).get("diziliş", "4-2-3-1"), FORMATION)

    async def send(self, event: str, **data):
        await self.socket.send_json({"event": event, "turn_id": self.turn_id, **data})

    async def begin_turn(self, question: str, kind: str):
        self.turn_id += 1
        self.turn_steps = 0
        self.turn_started_at = perf_counter()
        await self.send("turn_start", question=question, kind=kind, at=datetime.now(timezone.utc).isoformat())

    async def finish_turn(self):
        await self.send("finish", step_count=self.turn_steps,
                        duration_ms=round((perf_counter() - self.turn_started_at) * 1000, 1))

    async def start_step(self, name: str, title: str, source: str, layer: str, arguments: dict) -> int:
        self.turn_steps += 1
        await self.send("tool_start", step=self.turn_steps, name=name, title=title, source=source,
                        layer=layer, arguments=arguments)
        return self.turn_steps

    async def call(self, name: str, arguments: dict, label: str | None = None) -> dict:
        title = label or TOOL_LABELS[name]
        step = await self.start_step(name, title, TOOL_SOURCES[name], "mcp", arguments)
        start = perf_counter()
        result = await call_mcp_tool(self.session, name, arguments)
        await self.send("tool_end", step=step, name=name, title=title, result=result,
                        duration_ms=round((perf_counter() - start) * 1000, 1))
        if "kadro" in result and (name == "update_game_state" or
                                  (name == "evaluate_squad_challenge" and not arguments.get("change"))):
            self.state = result["kadro"]
            await self.send("state", state=self.state)
        self.latest_candidates = (arguments, result["adaylar"]) if result.get("adaylar") else None
        return result

    async def model_event(self, event: str, **info):
        if event == "model_start":
            self.model_step = await self.start_step(info["model"], "Evren model isteği", "Evren API", "model",
                                                    {"model": info["model"], "tool_choice": info["tool_choice"]})
        else:
            result = {"başarılı": info["ok"]}
            if "tool_count" in info:
                result["araç_çağrısı"] = info["tool_count"]
            if "status" in info:
                result["HTTP"] = info["status"]
            await self.send("tool_end", step=self.model_step, name=info["model"], title="Evren · model yanıtı",
                            result=result, duration_ms=info["duration_ms"])

    async def apply(self, change: dict, label: str) -> dict:
        proposal = await self.call("evaluate_squad_challenge", {"change": change}, f"Kontrol · {label}")
        if not proposal["başarılı"]:
            return proposal
        return await self.call("update_game_state", {
            "change": change, "expected_revision": proposal["kadro"]["revizyon"],
        }, f"Kaydet · {label}")

    def vacancies(self, position: str | None = None) -> list[str]:
        return [slot for slot, role in self.formation().items()
                if not self.state["yuvalar"][slot].get("player_id") and (position is None or role == position)]

    async def build_squad(self) -> str:
        open_slots = self.vacancies()
        count = 0
        unfilled = []
        for slot in open_slots:
            role = self.formation()[slot]
            search = await self.call("search_players", {
                "position": role, "max_price_eur": self.state["kalan_eur"],
                "min_rating": self.state["taban_reyting"], "order": "fiyat", "limit": 5,
            }, f"Aday ara · {role}")
            if not search["başarılı"]:
                return explanation(search)
            used = {p.get("player_id") for p in self.state["yuvalar"].values()}
            candidate = next((p for p in search["adaylar"] if p["player_id"] not in used), None)
            if candidate is None:
                unfilled.append(role)
                continue
            result = await self.apply({"slot": slot, "player_id": candidate["player_id"]}, candidate["ad"])
            if result["başarılı"]:
                count += 1
                await asyncio.sleep(0.22)
            else:
                unfilled.append(role)
        if unfilled:
            return f"{count} oyuncu eklendi. Şu mevkiler mevcut kısıtlarla boş kaldı: {', '.join(unfilled)}."
        upgrades = await self.improve_challenge()
        if self.state["challenge_tamam"]:
            progress = f"{count} oyuncu yerleştirildi. " if count else ""
            if upgrades:
                progress += f"Reyting için {upgrades} oyuncu değiştirildi. "
            return f"İlk 11 tamamlandı. {progress}Kalan bütçe {euros(self.state['kalan_eur'])}."
        return (f"İlk 11 sahada, challenge hâlâ taslak. Ortalama {self.state['ortalama']:.2f}, "
                f"hedef {self.state['hedef_ortalama']:g}, asgari oyuncu reytingi {self.state['taban_reyting']}. "
                "Bu tur bütçe dahilinde ulaşılabilen kadroyu kaydettim.")

    async def improve_challenge(self) -> int:
        floor = self.state["taban_reyting"]
        target = self.state["hedef_ortalama"]
        if self.state["challenge_tamam"] or not (floor or target):
            return 0
        slots = sorted(self.formation(), key=lambda slot: self.state["yuvalar"][slot]["reyting"])
        upgrades = 0
        for slot in slots:
            if self.state["challenge_tamam"]:
                break
            current = self.state["yuvalar"][slot]["reyting"]
            if current == 99 or current >= floor and self.state["ortalama"] >= target:
                continue
            minimum = max(floor, current + 1)
            result = await self.call("find_alternatives", {"slot": slot, "min_rating": minimum, "limit": 3},
                                     f"Reyting hedefi · {self.formation()[slot]}")
            if not result["başarılı"] or not result["adaylar"]:
                continue
            candidate = result["adaylar"][0]
            saved = await self.apply({"slot": slot, "player_id": candidate["player_id"],
                                      "min_candidate_rating": minimum}, candidate["ad"])
            if saved["başarılı"]:
                upgrades += 1
                await asyncio.sleep(0.22)
        return upgrades

    async def suggest(self, position: str, minimum: int, preferred_slot: str | None, limit: int = 3) -> str:
        minimum = max(minimum, self.state["taban_reyting"])
        slots = [slot for slot, role in self.formation().items() if role == position]
        vacant = self.vacancies(position)
        slot = preferred_slot if preferred_slot in slots else (vacant or slots)[0]
        result = await self.call("find_alternatives", {"slot": slot, "min_rating": minimum, "limit": limit})
        if not result["başarılı"]:
            return explanation(result)
        if not result["adaylar"]:
            return f"{position} için bütçeye ve bu reyting sınırına uyan aday bulunamadı."
        await self.send("candidates", players=result["adaylar"], slot=slot, occupied=not vacant or slot not in vacant)
        return f"{position} için bütçene uyan {len(result['adaylar'])} aday buldum."

    async def select(self, player_id: str, slot: str | None) -> str:
        result = await self.call("get_player_details", {"query": player_id})
        if not result["başarılı"]:
            return explanation(result)
        player = result["oyuncu"]
        slots = self.vacancies(player["mevki"])
        if slot and self.formation().get(slot) == player["mevki"]:
            target = slot
        elif slots:
            target = slots[0]
        else:
            return f"{player['mevki']} için boş yuva yok. Sohbette hangi mevkiyi değiştirmek istediğini yazabilirsin."
        saved = await self.apply({"slot": target, "player_id": player["player_id"],
                                  "min_candidate_rating": self.state["taban_reyting"]}, player["ad"])
        if not saved["başarılı"]:
            return explanation(saved)
        return self._format_transfer_reply(saved, player)

    def _format_transfer_reply(self, saved: dict, incoming: dict) -> str:
        summary = saved.get("transfer_özeti")
        if summary and summary.get("çıkan_oyuncu") and summary.get("gelen_oyuncu"):
            old = summary["çıkan_oyuncu"]
            new = summary["gelen_oyuncu"]
            status = summary["durum"]
            amount = summary["tutar_eur"]
            if status == "kâr":
                impact = f"{euros(amount)} kâr ettin."
            elif status == "zarar":
                impact = f"{euros(amount)} zarar ettin."
            else:
                impact = "Fiyat farkı yok (0 €)."
            return (
                f"{old['ad']} ({euros(old['fiyat_eur'])}) yerine {new['ad']} ({euros(new['fiyat_eur'])}) kadroya alındı. "
                f"{impact} Kalan bütçe {euros(self.state['kalan_eur'])}."
            )
        return f"{incoming['ad']} ({euros(incoming['fiyat_eur'])}) kadroya eklendi. Kalan bütçe {euros(self.state['kalan_eur'])}."

    async def replace(self, position: str, minimum: int, preferred_slot: str | None) -> str:
        minimum = max(minimum, self.state["taban_reyting"])
        slots = [slot for slot, role in self.formation().items() if role == position]
        if preferred_slot in slots:
            slot = preferred_slot
        elif len(slots) == 1:
            slot = slots[0]
        else:
            return f"Sahadan değiştirmek istediğin {position} yuvasını seç."
        outgoing = self.state["yuvalar"][slot]
        result = await self.call("search_players", {"position": position, "min_rating": minimum, "limit": 3})
        if not result["başarılı"]:
            return explanation(result)
        used = {p.get("player_id") for p in self.state["yuvalar"].values()}
        candidate = next((p for p in result["adaylar"] if p["player_id"] not in used), None)
        if candidate is None:
            return f"{position} için {minimum} reyting sınırına uyan yeni bir aday bulunamadı."
        proposed = {"slot": slot, "player_id": candidate["player_id"], "min_candidate_rating": minimum}
        saved = await self.apply(proposed, candidate["ad"])
        if not saved["başarılı"]:
            await self.send("decision", text=f"{candidate['ad']} elendi. {explanation(saved)} Alternatif aranıyor.")
            match = await self.call("find_alternatives", {"slot": slot, "min_rating": minimum, "limit": 3})
            if not match["başarılı"]:
                return explanation(match)
            if not match["adaylar"]:
                return f"{position} için bütçeye ve {minimum} reyting sınırına birlikte uyan aday bulunamadı."
            candidate = match["adaylar"][0]
            proposed["player_id"] = candidate["player_id"]
            saved = await self.apply(proposed, candidate["ad"])
        if not saved["başarılı"]:
            return explanation(saved)
        return self._format_transfer_reply(saved, candidate)

    async def chat(self, text: str, slot: str | None) -> str:
        request = normalize(text)
        if "kural" in request:
            return RULES
        if "kadro" in request and any(word in request for word in ("tamamla", "kur", "olustur")):
            return await self.build_squad()
        if "kadro" in request and any(word in request for word in ("goster", "durum", "ortalama")):
            result = await self.call("evaluate_squad_challenge", {})
            if not result["başarılı"]:
                return explanation(result)
            count = sum(bool(p.get("player_id")) for p in self.state["yuvalar"].values())
            average = self.state["ortalama"]
            rating_text = f" Ortalama reyting {average:.2f}." if average is not None else ""
            return f"Kadroda {count}/11 oyuncu var. Kalan bütçe {euros(self.state['kalan_eur'])}.{rating_text}"
        budget = re.search(
            r"\bbutce\w*\b.*\b(?:yap\w*|olsun|degistir\w*|artir\w*|arttir\w*|yukselt\w*|dusur\w*|azalt\w*|ekle\w*|cikar\w*|guncelle\w*|ayarla\w*)\b"
            r"|\b(?:artir\w*|arttir\w*|yukselt\w*|dusur\w*|azalt\w*|degistir\w*|guncelle\w*)\b.*\bbutce\w*\b",
            request,
        )
        if budget:
            return "Oturum bütçesi sohbet üzerinden sonradan değiştirilemez."
        details = re.match(r"(.+?)(?:['’]\s*)?(?:\s+bilgilerini\s+goster|\s+kimdir)\??$", text, flags=re.I)
        if details:
            result = await self.call("get_player_details", {"query": details[1]})
            if not result["başarılı"]:
                return explanation(result)
            player = result["oyuncu"]
            price = euros(player["fiyat_eur"]) if player["fiyat_eur"] is not None else "değer bilinmiyor"
            rating = str(player["reyting"]) if player["reyting"] is not None else "bilinmiyor"
            return f"{player['ad']} · {player['takım']} · {player['mevki']} · {player['yaş']} yaş · {price} · Reyting {rating}."
        position = next((role for role in POSITIONS if normalize(role) in request), self.formation().get(slot))
        rating = re.search(r"(?:en az\s+)?(\d{1,3})\s*(?:reyting|puan)", request)
        minimum = int(rating[1]) if rating else 0
        if minimum > 99:
            return "Reyting sınırını 0 ile 99 arasında girebilirsin."
        if position and ("degistir" in request or "yukselt" in request):
            return await self.replace(position, minimum, slot)
        if position and ("oner" in request or "ara" in request or "bul" in request):
            return await self.suggest(position, minimum, slot)
        if any(word in request for word in ("kural", "nasil oynanir", "ne yapmaliyim")):
            return ("Oyun kuralları: Seçtiğin dizilişe göre 11 kişilik Süper Lig kadrosu kurarsın. "
                    "Toplam maliyet bütçeyi aşamaz, her oyuncu yalnızca kendi mevkisine ve bir kez yazılabilir. "
                    "Sahadan yuva seçip transfer isteyebilir veya 'Kadroyu tamamla' ile otomatik doldurabilirsin.")
        if any(word in request for word in ("dizilis", "formasyon", "taktik")):
            return f"Desteklenen dizilişler ({len(FORMATIONS)} adet): {', '.join(FORMATIONS.keys())}."
        if any(word in request for word in ("merhaba", "selam", "nasilsin", "gunaydin", "iyi aksamlar")):
            return "Merhaba! Kadro kurma, oyuncu önerisi veya transfer işlemleri için hazırım. Ne yapmak istersin?"
        return "Bu oturumda kadro kurma, mevki önerisi, oyuncu bilgisi ve transfer istekleri çalışır. Örneğin “En az 70 reytingli sağ bek öner” yazabilirsin."

    async def live_chat(self, agent: Agent, text: str, slot: str | None) -> str:
        self.latest_candidates = None
        agent.state = {key: value for key, value in self.state.items()
                       if key not in {"yuvalar", "değişim_için_üst_fiyat_eur"}}
        request = normalize(text)
        full_squad = "kadro" in request and any(word in request for word in ("tamamla", "kur", "olustur"))
        try:
            message = await agent.ask(text, selected_slot=slot, tool_limit=45 if full_squad else 10)
        except httpx.HTTPStatusError as error:
            return f"Evren API isteği tamamlanamadı (HTTP {error.response.status_code})."
        except httpx.RequestError:
            return "Evren API’ye bağlanılamadı. Bağlantıyı kontrol edip tekrar deneyebilirsin."
        except (ValueError, KeyError, TypeError, IndexError):
            return "Evren API’den gelen yanıt okunamadı."
        if self.latest_candidates and any(word in request for word in ("oner", "ara", "bul")):
            arguments, candidates = self.latest_candidates
            position = candidates[0]["mevki"]
            if all(p["mevki"] == position for p in candidates):
                matching = [key for key, role in self.formation().items() if role == position]
                vacant = self.vacancies(position)
                preferred = arguments.get("slot", slot)
                target = preferred if preferred in matching else next(iter(vacant or matching), None)
                if target:
                    await self.send("candidates", players=candidates, slot=target, occupied=target not in vacant)
        return message


async def index(_):
    return FileResponse(WEB / "index.html")


async def endpoint(socket: WebSocket):
    origin = socket.headers.get("origin")
    host = socket.headers.get("host")
    if origin and origin != f"{socket.url.scheme.replace('ws', 'http', 1)}://{host}":
        await socket.close(code=1008)
        return
    await socket.accept()
    try:
        try:
            settings = ChallengeSettings.model_validate({"budget_eur": START_BUDGET, **dict(socket.query_params)})
        except ValidationError:
            await socket.send_json({"event": "startup_error", "text": "Challenge değerleri geçersiz. Alanları kontrol et."})
            await socket.close(code=1008)
            return
        try:
            evren = EvrenSettings.load()
        except ValueError:
            await socket.send_json({"event": "startup_error", "text": "Evren API ayarları geçersiz."})
            await socket.close(code=1011)
            return
        async with AsyncExitStack() as stack:
            session, tools = await stack.enter_async_context(connect_mcp(
                settings.budget_eur, empty=True, min_rating=settings.min_rating, target_average=settings.target_average,
                formation=settings.formation,
            ))
            workspace = Workspace(socket, session)
            agent = None
            if evren:
                http = await stack.enter_async_context(httpx.AsyncClient(timeout=70))
                model = EvrenModel(http, evren, on_event=workspace.model_event)
                agent = Agent(session, model, tools, trace=False, tool_runner=workspace.call,
                              on_decision=lambda text: workspace.send("decision", text=text))
            await workspace.send("ready", tools=[tool["function"]["name"] for tool in tools],
                                 provider="Evren LLM" if agent else "")
            await workspace.begin_turn("Oturum açılışı", "startup")
            await workspace.call("evaluate_squad_challenge", {}, "Oturum kadrosu")
            await workspace.finish_turn()
            async for raw in socket.iter_text():
                try:
                    request = json.loads(raw)
                except ValueError:
                    await workspace.begin_turn("Okunamayan istek", "system")
                    await workspace.send("message", text="Gönderilen istek okunamadı.")
                    await workspace.finish_turn()
                    continue
                if isinstance(request, dict) and request.get("action") == "settings":
                    await workspace.begin_turn("Challenge ayarları", "settings")
                    try:
                        updated = ChallengeSettings.model_validate(request.get("settings"))
                    except ValidationError:
                        await workspace.send("settings_result", ok=False, text="Challenge değerleri geçersiz.")
                    else:
                        result = await workspace.apply(updated.model_dump(), "Challenge ayarları")
                        success = result["başarılı"]
                        reason = explanation(result)
                        if not success and any(item["kod"] == "BÜTÇE_AŞIMI" for item in result.get("engeller", [])):
                            reason = f"Yeni bütçe, mevcut kadro maliyeti olan {euros(workspace.state['maliyet_eur'])} tutarını karşılamıyor."
                        await workspace.send("settings_result", ok=success,
                                             text="Challenge ayarları kaydedildi." if success else reason)
                    await workspace.finish_turn()
                    continue
                if not isinstance(request, dict) or not isinstance(request.get("text"), str):
                    await workspace.begin_turn("Geçersiz istek", "system")
                    await workspace.send("message", text="Gönderilen istek okunamadı.")
                    await workspace.finish_turn()
                    continue
                text = request["text"].strip()
                if not text or len(text) > 800:
                    await workspace.begin_turn("Geçersiz istek", "system")
                    await workspace.send("message", text="İstek 1–800 karakter aralığında olmalı.")
                    await workspace.finish_turn()
                    continue
                slot = request.get("slot")
                slot = slot if isinstance(slot, str) and slot in workspace.formation() else None
                await workspace.begin_turn(text, "chat")
                if request.get("action") == "remove" and slot:
                    result = await workspace.apply({"slot": slot, "player_id": ""}, f"{slot} temizlendi")
                    reply = f"{slot} yuvası temizlendi." if result.get("başarılı") else explanation(result)
                elif request.get("action") == "select" and isinstance(request.get("player_id"), str):
                    reply = await workspace.select(request["player_id"], slot)
                elif request.get("action") == "build":
                    reply = await workspace.build_squad()
                elif agent:
                    reply = await workspace.live_chat(agent, text, slot)
                else:
                    reply = await workspace.chat(text, slot)
                await workspace.send("message", text=reply)
                await workspace.finish_turn()
    except WebSocketDisconnect:
        pass


app = Starlette(routes=[Route("/", index), Route("/favicon.ico", lambda _: FileResponse(WEB / "favicon.svg", media_type="image/svg+xml")),
                        WebSocketRoute("/session", endpoint),
                        Mount("/assets", StaticFiles(directory=WEB))],
                middleware=[Middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "[::1]", "testserver"])])


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8765)
