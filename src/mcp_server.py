import argparse
from typing import Annotated, Literal

from mcp.server.fastmcp import FastMCP
from pydantic import Field, ValidationError

from game import Change, Game, issue, load_players


def make_server(game: Game) -> FastMCP:
    server = FastMCP("Süper Lig Fantezi Challenge", log_level="WARNING")
    preview: tuple[int, Change] | None = None

    @server.tool()
    def search_players(
        name: str = "", position: str | None = None,
        team: str | None = None,
        max_price_eur: Annotated[int | None, Field(ge=0)] = None,
        min_rating: Annotated[int, Field(ge=0, le=99)] = 0,
        min_age: Annotated[int | None, Field(ge=0, le=99)] = None,
        max_age: Annotated[int | None, Field(ge=0, le=99)] = None,
        eligible_only: bool | None = None,
        order: Annotated[Literal["reyting", "fiyat", "fiyat_azalan"], Field(description="Sıralama: reyting (en yüksek), fiyat (en ucuz), fiyat_azalan (en pahalı).")] = "reyting",
        limit: Annotated[int, Field(ge=1, le=10)] = 5,
    ) -> dict:
        """Oyuncuları ad, mevki, takım, fiyat, reyting ve yaşa göre ara. Ad verilirse varsayılan olarak tüm veri setine, aksi halde challenge havuzuna bak."""
        only_eligible = not name.strip() if eligible_only is None else eligible_only
        candidates = game.search(
            name, position, max_price_eur, min_rating, only_eligible, order, limit,
            team=team, min_age=min_age, max_age=max_age,
        )
        result = {"başarılı": True, "adaylar": [p.card() for p in candidates]}
        if name.strip() and not candidates:
            matches = game.search(name, eligible_only=False, limit=limit)
            if matches:
                result["filtre_dışı_eşleşmeler"] = [p.details() for p in matches]
                result["açıklama"] = "Oyuncu veri setinde bulundu. Arama filtreleri nedeniyle aday listesine girmedi."
        return result

    @server.tool()
    def get_player_details(query: str) -> dict:
        """Ad, soyad veya kimlikle tüm veri setinde oyuncu ayrıntılarını ve kadro engellerini bul."""
        return game.details(query)

    @server.tool()
    def evaluate_squad_challenge(change: Change | None = None) -> dict:
        """Kadro durumunu oku veya bir hamleyi kaydetmeden önizle. Engelleri, hedefleri ve revizyonu döndür."""
        nonlocal preview
        result = game.evaluate(change)
        if change is not None:
            preview = (game.revision, change) if result["başarılı"] else None
        return result

    @server.tool()
    def find_alternatives(
        slot: str, min_rating: Annotated[int, Field(ge=0, le=99)] = 0,
        max_price_eur: Annotated[int | None, Field(ge=0)] = None,
        order: Annotated[Literal["reyting", "fiyat", "fiyat_azalan"], Field(description="Sıralama: reyting (en yüksek), fiyat (en ucuz), fiyat_azalan (en pahalı).")] = "reyting",
        limit: Annotated[int, Field(ge=1, le=10)] = 5,
    ) -> dict:
        """Kadro yuvasına, çıkan oyuncunun açtığı bütçeye ve asgari reytinge göre uygun seçenekleri reytinge veya fiyata göre sırala."""
        return game.alternatives(slot, min_rating, max_price_eur, limit, order=order)

    @server.tool()
    def update_game_state(change: Change, expected_revision: int) -> dict:
        """Onaylanmış hamleyi veya challenge kuralını tek işlemde uygula. Önizlemenin revizyonunu kullan."""
        nonlocal preview
        if expected_revision != game.revision:
            return game.update(change, expected_revision)
        if preview != (expected_revision, change):
            return {"başarılı": False, "engeller": [issue(
                "ÖNİZLEME_GEREKLİ", "Bu hamleyi aynı argümanlarla değerlendirip tekrar dene.")],
                "kadro": game.state()}
        preview = None
        return game.update(change, expected_revision)

    return server


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--butce", type=int)
    parser.add_argument("--bos-kadro", action="store_true")
    parser.add_argument("--taban-reyting", type=int, default=0)
    parser.add_argument("--hedef-ortalama", type=float, default=0)
    parser.add_argument("--dizilis", type=str, default="4-2-3-1")
    args = parser.parse_args()
    try:
        settings = Change(budget_eur=args.butce, min_rating=args.taban_reyting, target_average=args.hedef_ortalama)
    except ValidationError as error:
        parser.error(str(error))
    make_server(Game(load_players(), settings.budget_eur, args.bos_kadro, min_rating=settings.min_rating,
                     target_average=settings.target_average, formation=args.dizilis)).run(transport="stdio")
