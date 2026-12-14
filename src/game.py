from __future__ import annotations

import csv
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field


DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "super_lig_guncel_2026-12-12.csv"
FORMATIONS: dict[str, dict[str, str]] = {
    "4-2-3-1": {
        "KL": "Kaleci", "SGB": "Sağ bek", "STP1": "Stoper", "STP2": "Stoper",
        "SLB": "Sol bek", "6-1": "6 numara", "6-2": "6 numara", "10": "10 numara",
        "SGK": "Sağ kanat", "SLK": "Sol kanat", "SF": "Santrafor",
    },
    "4-3-3": {
        "KL": "Kaleci", "SGB": "Sağ bek", "STP1": "Stoper", "STP2": "Stoper",
        "SLB": "Sol bek", "6": "6 numara", "8-1": "8 numara", "8-2": "8 numara",
        "SGK": "Sağ kanat", "SLK": "Sol kanat", "SF": "Santrafor",
    },
    "4-4-2": {
        "KL": "Kaleci", "SGB": "Sağ bek", "STP1": "Stoper", "STP2": "Stoper",
        "SLB": "Sol bek", "SGO": "Sağ orta saha", "8-1": "8 numara", "8-2": "8 numara",
        "SLO": "Sol orta saha", "SF1": "Santrafor", "SF2": "Santrafor",
    },
    "4-1-4-1": {
        "KL": "Kaleci", "SGB": "Sağ bek", "STP1": "Stoper", "STP2": "Stoper",
        "SLB": "Sol bek", "6": "6 numara", "SGO": "Sağ orta saha", "8-1": "8 numara",
        "8-2": "8 numara", "SLO": "Sol orta saha", "SF": "Santrafor",
    },
    "4-2-2-2": {
        "KL": "Kaleci", "SGB": "Sağ bek", "STP1": "Stoper", "STP2": "Stoper",
        "SLB": "Sol bek", "6-1": "6 numara", "6-2": "6 numara", "10-1": "10 numara",
        "10-2": "10 numara", "SF1": "Santrafor", "SF2": "Santrafor",
    },
    "4-3-1-2": {
        "KL": "Kaleci", "SGB": "Sağ bek", "STP1": "Stoper", "STP2": "Stoper",
        "SLB": "Sol bek", "6": "6 numara", "8-1": "8 numara", "8-2": "8 numara",
        "10": "10 numara", "SF1": "Santrafor", "SF2": "Santrafor",
    },
    "4-3-2-1": {
        "KL": "Kaleci", "SGB": "Sağ bek", "STP1": "Stoper", "STP2": "Stoper",
        "SLB": "Sol bek", "6": "6 numara", "8-1": "8 numara", "8-2": "8 numara",
        "SGK": "Sağ kanat", "SLK": "Sol kanat", "SF": "Santrafor",
    },
    "4-4-1-1": {
        "KL": "Kaleci", "SGB": "Sağ bek", "STP1": "Stoper", "STP2": "Stoper",
        "SLB": "Sol bek", "SGO": "Sağ orta saha", "8-1": "8 numara", "8-2": "8 numara",
        "SLO": "Sol orta saha", "10": "10 numara", "SF": "Santrafor",
    },
    "3-5-2": {
        "KL": "Kaleci", "STP1": "Stoper", "STP2": "Stoper", "STP3": "Stoper",
        "SGO": "Sağ orta saha", "6": "6 numara", "8-1": "8 numara", "8-2": "8 numara",
        "SLO": "Sol orta saha", "SF1": "Santrafor", "SF2": "Santrafor",
    },
    "3-4-3": {
        "KL": "Kaleci", "STP1": "Stoper", "STP2": "Stoper", "STP3": "Stoper",
        "SGO": "Sağ orta saha", "8-1": "8 numara", "8-2": "8 numara", "SLO": "Sol orta saha",
        "SGK": "Sağ kanat", "SLK": "Sol kanat", "SF": "Santrafor",
    },
    "3-4-2-1": {
        "KL": "Kaleci", "STP1": "Stoper", "STP2": "Stoper", "STP3": "Stoper",
        "SGO": "Sağ orta saha", "8-1": "8 numara", "8-2": "8 numara", "SLO": "Sol orta saha",
        "10-1": "10 numara", "10-2": "10 numara", "SF": "Santrafor",
    },
    "3-4-1-2": {
        "KL": "Kaleci", "STP1": "Stoper", "STP2": "Stoper", "STP3": "Stoper",
        "SGO": "Sağ orta saha", "8-1": "8 numara", "8-2": "8 numara", "SLO": "Sol orta saha",
        "10": "10 numara", "SF1": "Santrafor", "SF2": "Santrafor",
    },
    "5-3-2": {
        "KL": "Kaleci", "SGB": "Sağ bek", "STP1": "Stoper", "STP2": "Stoper",
        "STP3": "Stoper", "SLB": "Sol bek", "8-1": "8 numara", "8-2": "8 numara",
        "10": "10 numara", "SF1": "Santrafor", "SF2": "Santrafor",
    },
    "5-4-1": {
        "KL": "Kaleci", "SGB": "Sağ bek", "STP1": "Stoper", "STP2": "Stoper",
        "STP3": "Stoper", "SLB": "Sol bek", "SGO": "Sağ orta saha", "8-1": "8 numara",
        "8-2": "8 numara", "SLO": "Sol orta saha", "SF": "Santrafor",
    },
    "4-5-1": {
        "KL": "Kaleci", "SGB": "Sağ bek", "STP1": "Stoper", "STP2": "Stoper",
        "SLB": "Sol bek", "SGO": "Sağ orta saha", "6": "6 numara", "8-1": "8 numara",
        "8-2": "8 numara", "SLO": "Sol orta saha", "SF": "Santrafor",
    },
}
FORMATION = FORMATIONS["4-2-3-1"]
POSITION_ALIASES = {
    "kl": "kaleci", "gk": "kaleci",
    "sgb": "sag bek", "rb": "sag bek", "sagbek": "sag bek",
    "stp": "stoper", "stp1": "stoper", "stp2": "stoper", "cb": "stoper", "merkez defans": "stoper",
    "slb": "sol bek", "lb": "sol bek", "solbek": "sol bek",
    "6": "6 numara", "6-1": "6 numara", "6-2": "6 numara", "cdm": "6 numara", "dm": "6 numara",
    "on libero": "6 numara", "onlibero": "6 numara", "defansif orta saha": "6 numara", "dos": "6 numara",
    "8": "8 numara", "cm": "8 numara", "merkez orta saha": "8 numara",
    "10": "10 numara", "cam": "10 numara", "am": "10 numara", "ofansif orta saha": "10 numara",
    "oos": "10 numara", "on numara": "10 numara",
    "sgk": "sag kanat", "rw": "sag kanat", "sagkanat": "sag kanat",
    "slk": "sol kanat", "lw": "sol kanat", "solkanat": "sol kanat",
    "rm": "sag orta saha", "lm": "sol orta saha",
    "sf": "santrafor", "st": "santrafor", "cf": "santrafor", "fw": "santrafor", "forvet": "santrafor",
}


def resolve_position(position: str) -> str:
    key = normalize(position)
    return POSITION_ALIASES.get(key, key)


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.casefold().replace("ı", "i"))
    return " ".join("".join(char for char in value if not unicodedata.combining(char)).split())


def normalize_name(value: str) -> str:
    value = normalize(value).replace("’", "'")
    return re.sub(r"'(?:[iuae]|[y][iuae]|[dt]a[n]?|[dt]e[n]?|[n]?[iua][n])$", "", value)


@dataclass(frozen=True)
class Player:
    id: str
    name: str
    team: str
    position: str
    age: int
    price_eur: int | None
    rating: int | None
    eligible: bool
    availability: str
    injury: str
    source: str
    injury_date: str = ""
    expected_return: str = ""

    def card(self) -> dict:
        return {
            "player_id": self.id, "ad": self.name, "takım": self.team, "mevki": self.position,
            "yaş": self.age, "fiyat_eur": self.price_eur, "reyting": self.rating,
            "challenge_havuzu": self.eligible,
        }

    def eligibility_reasons(self) -> list[str]:
        if self.eligible:
            return []
        reasons = []
        if self.availability and self.availability != "Bildirim yok":
            reasons.append(self.availability)
        if self.price_eur is None:
            reasons.append("Piyasa değeri bilinmiyor")
        if self.rating is None:
            reasons.append("Reyting bilinmiyor")
        return reasons or ["Challenge havuzuna dahil edilmemiş"]

    def details(self) -> dict:
        return {**self.card(), "yaş": self.age, "sakatlık": self.injury, "uygunluk": self.availability,
                "uygunluk_engelleri": self.eligibility_reasons(), "sakatlık_kayıt_tarihi": self.injury_date or None,
                "tahmini_dönüş": self.expected_return or None, "kaynak": self.source}


def load_players(path: Path = DATA_FILE) -> dict[str, Player]:
    with path.open(encoding="utf-8-sig", newline="") as file:
        players = {}
        for row in csv.DictReader(file):
            price = int(row["piyasa_degeri_eur"]) if row["piyasa_degeri_eur"] else None
            rating = int(row["fc27_reyting"]) if row["fc27_reyting"] else None
            player = Player(
                row["oyuncu_id"], row["ad_soyad"], row["takim"], row["mevki"], int(row["yas"]),
                price, rating, row["challenge_havuzu"] == "1" and price is not None and rating is not None,
                row["kadro_uygunlugu"], row["sakatlik_durumu"], row["kadro_kaynagi"],
                row.get("sakatlik_kayit_tarihi", ""), row.get("beklenen_donus", ""),
            )
            if player.id in players:
                raise ValueError(f"CSV'de tekrarlanan oyuncu kimliği: {player.id}")
            players[player.id] = player
    return players


class Change(BaseModel):
    model_config = ConfigDict(extra="forbid")

    slot: str | None = Field(None, description="Aktif dizilişteki kadro yuvası kodu.")
    player_id: str | None = Field(None, description="Yeni oyuncunun kimliği. Slot verilip bu alan boş bırakılırsa oyuncu çıkartılır.")
    min_candidate_rating: int = Field(0, ge=0, le=99, description="Bu hamlede gelen oyuncu için kesin alt sınır.")
    max_candidate_price_eur: int | None = Field(None, ge=0, description="Gelen oyuncuya ödenebilecek azami bedel.")
    budget_eur: int | None = Field(None, ge=0, description="Yeni toplam bütçe, tam avro.")
    min_rating: int | None = Field(None, ge=0, le=99, description="Yeni challenge taban reytingi.")
    target_average: float | None = Field(None, ge=0, le=99, description="Yeni challenge ortalama reyting hedefi.")


def issue(code: str, message: str, **facts: object) -> dict:
    return {"kod": code, "açıklama": message, **facts}


class Game:
    def __init__(self, players: dict[str, Player], budget_eur: int | None = None, empty: bool = False,
                 *, min_rating: int = 0, target_average: float = 0, formation: str = "4-2-3-1"):
        self.players = players
        self.formation_name = formation if formation in FORMATIONS else "4-2-3-1"
        self.formation = dict(FORMATIONS[self.formation_name])
        self.squad: dict[str, str] = {}
        self.revision = 0
        self.min_rating = min_rating
        self.target_average = target_average
        self.budget = 30_000_000 if budget_eur is None else budget_eur
        if not empty:
            self._start_demo(budget_eur)

    def set_formation(self, formation: str) -> None:
        if formation in FORMATIONS and formation != self.formation_name:
            self.formation_name = formation
            self.formation = dict(FORMATIONS[formation])
            self.squad = {slot: pid for slot, pid in self.squad.items() if slot in self.formation}
            self.revision += 1

    def _start_demo(self, budget_eur: int | None) -> None:
        ordered = sorted((p for p in self.players.values() if p.eligible), key=lambda p: (p.price_eur, -p.rating, p.id))
        for slot, position in self.formation.items():
            candidate = next((p for p in ordered if p.position == position and p.id not in self.squad.values()), None)
            if candidate is None:
                raise ValueError(f"Demo kadrosu için {position} oyuncusu bulunamadı.")
            if budget_eur is None or self._cost(self.squad) + candidate.price_eur <= budget_eur:
                self.squad[slot] = candidate.id
        if budget_eur is None:
            self.budget = self._cost(self.squad) + 1_500_000

    def _cost(self, squad: dict[str, str]) -> int:
        return sum(self.players[player_id].price_eur for player_id in squad.values())

    def search(self, name: str = "", position: str | None = None, max_price_eur: int | None = None,
               min_rating: int = 0, eligible_only: bool = True, order: str = "reyting", limit: int = 5,
               *, team: str | None = None, min_age: int | None = None, max_age: int | None = None) -> list[Player]:
        query = normalize_name(name)
        normalized_position = resolve_position(position) if position else None
        normalized_team = normalize(team) if team and team.strip() else None
        matches = [
            p for p in self.players.values()
            if query in normalize_name(p.name)
            and (normalized_position is None or normalize(p.position) == normalized_position)
            and (normalized_team is None or normalized_team in normalize(p.team))
            and (not eligible_only or p.eligible)
            and (max_price_eur is None or p.price_eur is not None and p.price_eur <= max_price_eur)
            and (min_rating == 0 or p.rating is not None and p.rating >= min_rating)
            and (min_age is None or p.age >= min_age)
            and (max_age is None or p.age <= max_age)
        ]
        def price(p: Player) -> float:
            return p.price_eur if p.price_eur is not None else float("inf")
        if order == "fiyat":
            matches.sort(key=lambda p: (price(p), -(p.rating or 0), p.name))
        elif order == "fiyat_azalan":
            matches.sort(key=lambda p: (-(p.price_eur if p.price_eur is not None else -1), -(p.rating or 0), p.name))
        else:
            matches.sort(key=lambda p: (-(p.rating or 0), price(p), p.name))
        return matches[:limit]

    def details(self, query: str) -> dict:
        name = normalize_name(query)
        exact = [p for p in self.players.values() if query.strip() == p.id or name == normalize_name(p.name)]
        matches = exact or self.search(query, eligible_only=False, limit=5)
        if not matches or not name:
            return {"başarılı": False, "hata": issue("OYUNCU_BULUNAMADI", "Bu ad veya kimlikle oyuncu bulunamadı.")}
        if len(matches) > 1:
            return {"başarılı": False, "hata": issue("AD_BELİRSİZ", "Birden fazla eşleşme var."),
                    "eşleşmeler": [p.card() for p in matches[:5]]}
        return {"başarılı": True, "oyuncu": matches[0].details()}

    def state(self) -> dict:
        return self._evaluate(None)[0]["kadro"]

    def _evaluate(self, change: Change | None) -> tuple[dict, dict[str, str]]:
        squad = dict(self.squad)
        hard: list[dict] = []
        soft: list[dict] = []
        change = change or Change()
        has_squad_change = any((
            change.slot is not None,
            change.player_id is not None,
            bool(change.min_candidate_rating),
            change.max_candidate_price_eur is not None,
        ))
        has_rule_change = any((
            change.budget_eur is not None,
            change.min_rating is not None,
            change.target_average is not None,
        ))
        if has_squad_change and has_rule_change:
            hard.append(issue(
                "KARMA_HAMLE",
                "Oyuncu değişikliği ile bütçe veya challenge kuralı güncellemesi aynı hamlede yapılamaz.",
            ))
            budget, floor, target = self.budget, self.min_rating, self.target_average
        else:
            budget = self.budget if change.budget_eur is None else change.budget_eur
            floor = self.min_rating if change.min_rating is None else change.min_rating
            target = self.target_average if change.target_average is None else change.target_average

        if has_squad_change and has_rule_change:
            pass
        elif change.slot is None and change.player_id is not None:
            hard.append(issue("YUVA_GEREKLİ", "Önerilen oyuncu için kadro yuvası gerekli."))
        elif change.player_id is None and (change.min_candidate_rating or change.max_candidate_price_eur is not None):
            hard.append(issue("ADAY_GEREKLİ", "Bir adayın fiyatını veya reytingini sınamak için aday kimliği gerekli."))
        elif change.slot is not None:
            slot = change.slot
            candidate = self.players.get(change.player_id)
            if slot not in self.formation:
                hard.append(issue("GEÇERSİZ_YUVA", f"Bu yuva {self.formation_name} dizilişinde yok."))
            elif change.player_id in (None, ""):
                squad.pop(slot, None)
            elif candidate is None:
                hard.append(issue("OYUNCU_BULUNAMADI", "Önerilen oyuncu kimliği bulunamadı."))
            elif not candidate.eligible:
                reasons = ", ".join(candidate.eligibility_reasons())
                hard.append(issue("OYUNCU_UYGUN_DEĞİL", f"{candidate.name} kadroya alınamıyor. {reasons}.",
                                  oyuncu=candidate.details()))
                if candidate.price_eur is not None and candidate.position == self.formation[slot]:
                    outgoing = self.players.get(squad.get(slot))
                    projected = self._cost(squad) + candidate.price_eur - (outgoing.price_eur if outgoing else 0)
                    if projected > budget:
                        hard.append(issue("BÜTÇE_AŞIMI", "Bu oyuncunun eklenmesi toplam bütçeyi aşar.",
                                          aşım_eur=projected - budget))
            elif candidate.position != self.formation[slot]:
                hard.append(issue("MEVKİ_UYUŞMUYOR", f"{slot} yuvası {self.formation[slot]} gerektiriyor."))
            elif candidate.id in squad.values() and squad.get(slot) != candidate.id:
                hard.append(issue("OYUNCU_ZATEN_KADRODA", "Aynı oyuncu iki farklı yuvada bulunamaz."))
            elif candidate.rating < change.min_candidate_rating:
                hard.append(issue("ADAY_REYTİNGİ_DÜŞÜK", "Aday bu hamlenin taban reytingine ulaşmıyor."))
            elif change.max_candidate_price_eur is not None and candidate.price_eur > change.max_candidate_price_eur:
                hard.append(issue("ADAY_PAHALI", "Aday için belirlenen azami fiyat aşılıyor."))
            else:
                squad[slot] = candidate.id

        cost = self._cost(squad)
        if cost > budget:
            hard.append(issue("BÜTÇE_AŞIMI", "Kadro toplam bütçeyi aşıyor.", aşım_eur=cost - budget))
        selected = [self.players[player_id] for player_id in squad.values()]
        scores = [player.rating for player in selected]
        average = sum(scores) / len(scores) if scores else None
        missing = [slot for slot in self.formation if slot not in squad]
        if missing:
            soft.append(issue("KADRO_EKSİK", "Dizilişte boş yuvalar var.", yuvalar=missing))
        if target and (average is None or average < target):
            soft.append(issue("ORTALAMA_DÜŞÜK", "Kadro ortalaması hedefin altında.", hedef=target))
        below_floor = [p.name for p in selected if p.rating < floor]
        if below_floor:
            soft.append(issue("TABAN_REYTİNG", "Bazı oyuncular challenge tabanının altında.", oyuncular=below_floor))

        state = {
            "revizyon": self.revision, "diziliş": self.formation_name, "bütçe_eur": budget,
            "maliyet_eur": cost, "kalan_eur": budget - cost,
            "ortalama": round(average, 2) if average is not None else None,
            "taban_reyting": floor, "hedef_ortalama": target, "challenge_tamam": not hard and not soft,
            "yuvalar": {slot: self.players[squad[slot]].card() if slot in squad else {"mevki": position}
                        for slot, position in self.formation.items()},
        }
        result: dict[str, object] = {"başarılı": not hard, "engeller": hard, "challenge_ihlalleri": soft, "kadro": state}
        if change.slot in self.formation:
            outgoing = self.players.get(self.squad.get(change.slot))
            state["değişim_için_üst_fiyat_eur"] = budget - self._cost(self.squad) + (outgoing.price_eur if outgoing else 0)
            incoming = self.players.get(squad.get(change.slot))
            summary = self._transfer_summary(change.slot, outgoing, incoming)
            if summary is not None:
                result["transfer_özeti"] = summary
        return result, squad

    def _transfer_summary(self, slot: str, outgoing: Player | None, incoming: Player | None) -> dict | None:
        if outgoing is None or (incoming is not None and outgoing.id == incoming.id):
            return None
        outgoing_info = {
            "player_id": outgoing.id, "ad": outgoing.name, "takım": outgoing.team,
            "fiyat_eur": outgoing.price_eur, "reyting": outgoing.rating,
        }
        if incoming is None:
            return {
                "yuva": slot, "mevki": self.formation[slot],
                "çıkan_oyuncu": outgoing_info, "gelen_oyuncu": None,
                "fiyat_farkı_eur": -outgoing.price_eur, "bütçe_etkisi_eur": outgoing.price_eur,
                "durum": "kâr", "tutar_eur": outgoing.price_eur, "reyting_farkı": None,
            }
        budget_impact = outgoing.price_eur - incoming.price_eur
        status = "kâr" if budget_impact > 0 else ("zarar" if budget_impact < 0 else "nötr")
        return {
            "yuva": slot, "mevki": self.formation[slot],
            "çıkan_oyuncu": outgoing_info,
            "gelen_oyuncu": {
                "player_id": incoming.id, "ad": incoming.name, "takım": incoming.team,
                "fiyat_eur": incoming.price_eur, "reyting": incoming.rating,
            },
            "fiyat_farkı_eur": incoming.price_eur - outgoing.price_eur,
            "bütçe_etkisi_eur": budget_impact,
            "durum": status,
            "tutar_eur": abs(budget_impact),
            "reyting_farkı": incoming.rating - outgoing.rating,
        }

    def _rejected_result(self, result: dict) -> dict:
        preview = result["kadro"]
        current = self.state()
        if "değişim_için_üst_fiyat_eur" in preview:
            current["değişim_için_üst_fiyat_eur"] = preview["değişim_için_üst_fiyat_eur"]
        result["kadro"] = current
        result.pop("transfer_özeti", None)
        result["denenen_hamle_özeti"] = {
            "bütçe_eur": preview["bütçe_eur"],
            "maliyet_eur": preview["maliyet_eur"],
            "kalan_eur": preview["kalan_eur"],
            "ortalama": preview["ortalama"],
        }
        return result

    def evaluate(self, change: Change | None = None) -> dict:
        result, _ = self._evaluate(change)
        if change is not None:
            result["kaydedildi"] = False
            if not result["başarılı"]:
                return self._rejected_result(result)
        return result

    def update(self, change: Change, expected_revision: int) -> dict:
        if expected_revision != self.revision:
            return {"başarılı": False, "engeller": [issue("GÜNCEL_OLMAYAN_REVİZYON", "Kadro değişti. Hamleyi yeniden değerlendir.")],
                    "kadro": self.state()}
        if change.slot and change.player_id == "" and change.slot in self.formation:
            outgoing = self.players.get(self.squad.get(change.slot))
            self.squad.pop(change.slot, None)
            self.revision += 1
            result = self.evaluate()
            result["kaydedildi"] = True
            summary = self._transfer_summary(change.slot, outgoing, None)
            if summary is not None:
                result["transfer_özeti"] = summary
            return result
        result, squad = self._evaluate(change)
        if not result["başarılı"]:
            # Reddedilen kayıtta yetkili mevcut kadroyu döndür; denenen oyuncuyu yuvada gösterme.
            result["kaydedildi"] = False
            return self._rejected_result(result)
        state = result["kadro"]
        if (squad, state["bütçe_eur"], state["taban_reyting"], state["hedef_ortalama"]) == (
            self.squad, self.budget, self.min_rating, self.target_average
        ):
            result["kaydedildi"] = True
            return result
        self.squad = squad
        self.budget = state["bütçe_eur"]
        self.min_rating = state["taban_reyting"]
        self.target_average = state["hedef_ortalama"]
        self.revision += 1
        state["revizyon"] = self.revision
        result["kaydedildi"] = True
        return result

    def alternatives(self, slot: str, min_rating: int, max_price_eur: int | None, limit: int,
                     order: str = "reyting") -> dict:
        if slot not in self.formation:
            return {"başarılı": False, "hata": issue("GEÇERSİZ_YUVA", f"Bu yuva {self.formation_name} dizilişinde yok.")}
        budget = self.budget - self._cost(self.squad)
        outgoing = self.players.get(self.squad.get(slot))
        if outgoing:
            budget += outgoing.price_eur
        if max_price_eur is not None:
            budget = min(budget, max_price_eur)
        candidates = []
        for p in self.search(position=self.formation[slot], max_price_eur=budget,
                             min_rating=min_rating, order=order, limit=len(self.players)):
            if p.id in self.squad.values():
                continue
            result = self.evaluate(Change(slot=slot, player_id=p.id, min_candidate_rating=min_rating,
                                          max_candidate_price_eur=max_price_eur))
            candidates.append({**p.card(), "yeni_ortalama": result["kadro"]["ortalama"],
                               "kalan_eur": result["kadro"]["kalan_eur"],
                               "fiyat_farkı_eur": p.price_eur - (outgoing.price_eur if outgoing else 0),
                               "challenge_tamam": result["kadro"]["challenge_tamam"]})
        if order not in {"fiyat", "fiyat_azalan"}:
            candidates.sort(key=lambda p: not p["challenge_tamam"])
        return {"başarılı": True, "üst_fiyat_eur": budget, "adaylar": candidates[:limit]}
