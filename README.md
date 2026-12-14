# Süper Lig Akıllı Kadro Mühendisi

**Model Context Protocol (MCP)** ve Büyük Dil Modelleri tabanlı **Agentic AI** kadro planlama sistemi.

Kullanıcı; belirlediği toplam bütçe ve **15 taktik diziliş** arasından yaptığı seçim doğrultusunda 11 kişilik Süper Lig kadrosu kurar; doğal dille transfer, oyuncu arama, alternatif üretme ve bütçe kontrolü işlemlerini yürütür. Yapay zekâ ajanı, beş işlevsel aracı ayrı bir FastMCP sunucusundan (`src/mcp_server.py`) çalışma anında keşfeder ve her araçtan dönen gözleme göre sonraki adımı dinamik olarak planlar.

---

## Temel Özellikler

- **Çalışma Anında MCP Araç Keşfi:** Agent açılışta `stdio` üzerinden MCP sunucusuna bağlanır ve 5 aracın JSON şemasını dinamik olarak keşfeder; kod içinde sabit bir araç sırası yoktur.
- **Gözleme Göre Dinamik Karar Döngüsü:** Bütçe aşımı, sakatlık veya mevki uyumsuzluğu gibi engellerde LLM ara gözlemi okuyarak alternatif arama ve yeniden planlama adımlarına geçer.
- **Önizleme + Revizyon Kilidi ile Güvenli Kayıt:** `update_game_state` aracı, öncesinde önizleme yapılmadan ve güncel revizyon eşleşmeden kadro durumunu değiştirmez.
- **504 Süper Lig Oyuncusu & 15 Taktik Diziliş:** `data/super_lig_guncel_2026-12-12.csv` veri seti (18 kulüp) ve `4-2-3-1`, `4-3-3`, `3-5-2`, `5-3-2` gibi 15 farklı diziliş desteği.
- **Canlı İşlem İzi ve Görsel Dışa Aktarım:** Web arayüzünde keşfedilen araçlar, çağrı sırası, süreler ve gözlemler canlı izlenebilir, JSON olarak indirilebilir ve kurulan kadro PNG kartı olarak dışa aktarılabilir.

---

## Sistem Mimarisi

```mermaid
flowchart TD
    A[Kullanıcı İsteği — Doğal Dil<br/>Web Arayüzü veya Terminal] --> B[Yapay Zekâ Ajanı ve Büyük Dil Modeli<br/>EvrenModel • Bağlam ve Doğrulama Katmanı]
    B --> C[MCP İstemcisi — stdio<br/>Çalışma Anı Araç Keşfi ve Çağrı]
    C -->|MCP Protokolü| D[Özel FastMCP Sunucusu ve Oyun Motoru<br/>5 MCP Aracı • 504 Oyuncu • 15 Diziliş]
    D --> E[Yapılandırılmış Araç Gözlemi<br/>JSON Sonuç • Engeller • Revizyon]
    E --> F{Görev Tamamlandı mı?}
    F -->|Hayır — Yeni Karar| B
    F -->|Evet| G[Doğrulanmış Nihai Yanıt ve Canlı İşlem İzi]
```

---

## Çalışma Anında Keşfedilen 5 MCP Aracı

| MCP Aracı | Tür | Görevi |
| :--- | :---: | :--- |
| `search_players` | Salt Okunur | Ad, mevki, kulüp, yaş, bütçe ve reyting kriterlerine göre oyuncu arar. |
| `get_player_details` | Salt Okunur | Tekil oyuncunun yaşı, reytingi, piyasa değeri ve sakatlık bilgisini getirir. |
| `find_alternatives` | Salt Okunur | Çıkarılacak oyuncunun açtığı bütçeyi de hesaba katarak uygun adayları sıralar. |
| `evaluate_squad_challenge` | Önizleme | Mevcut kadroyu veya önerilen transferi kurallar ve kâr/zarar açısından kayıtsız doğrular. |
| `update_game_state` | Kilitli Yazma | Zorunlu önizleme ve güncel `expected_revision` eşleşmesiyle kadroya atomik kayıt yapar. |

---

## Arayüzden Görünümler

| Challenge Ayarları (15 Taktik Diziliş) | Canlı Web Arayüzü ve 4-2-3-1 Kadro |
| :---: | :---: |
| ![Challenge Ayarları](assets/01_challenge_ayarlari_15_dizilis.png) | ![Canlı Web Arayüzü](assets/02_tamamlanmis_kadro_4-2-3-1.png) |

| Canlı MCP İşlem İzi Paneli | İndirilen PNG Kadro Kartı |
| :---: | :---: |
| ![Canlı MCP İşlem İzi](assets/04_canli_mcp_islem_izi_trace.png) | ![PNG Kadro Kartı](assets/05_indirilen_kadro_gorseli_4-2-3-1.png) |

---

## Proje Yapısı

```text
Proje/
├── src/
│   ├── agent.py          # MCP istemcisi, dinamik araç keşfi ve LLM karar döngüsü
│   ├── mcp_server.py     # FastMCP sunucusu ve 5 işlevsel MCP aracı
│   ├── game.py           # 15 diziliş, bütçe/mevki kuralları ve revizyon yönetimi
│   ├── evren.py          # Evren API ve OpenAI uyumlu yedekli LLM istemcisi
│   ├── gui.py            # Starlette + Uvicorn + WebSocket canlı web arayüzü
│   └── demo.py           # API anahtarı gerektirmeyen çevrimdışı demo akışı
├── data/
│   └── super_lig_guncel_2026-12-12.csv
├── web/                  # index.html, style.css, app.js, favicon.svg, bot-avatar.svg
├── tests/
│   └── test_mcp.py       # 16 otomatik birim ve MCP entegrasyon testi
├── assets/               # README ekran görüntüleri
├── docs/                 # Proje raporu ve sunum dosyaları
├── requirements.txt
└── README.md
```

---

## Kurulum ve Çalıştırma

### 1. Ortam Kurulumu

Python 3.11 veya üzeri bir sürümle proje dizininde sanal ortam oluşturup bağımlılıkları yükleyin:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. API Yapılandırması

Proje kök dizininde bir `.env` dosyası oluşturun (`.env` dosyası `.gitignore` ile korunur, repoda paylaşılmaz):

```env
EVREN_API_KEY=api_anahtariniz
EVREN_BASE_URL=https://api.evren.example/v1
EVREN_MODEL_CHAIN=qwen3.8-flash-next,gemma-4-31b
EVREN_MAX_TOKENS=1024
```

> Evren API yerine OpenAI uyumlu başka bir sağlayıcı kullanmak için `OPENAI_API_KEY`, `OPENAI_BASE_URL` ve `OPENAI_MODEL` değişkenleri tanımlanabilir.

### 3. Web Arayüzünü Başlatma (Önerilen)

```powershell
.\.venv\Scripts\python.exe src\gui.py
```

Tarayıcıdan [http://127.0.0.1:8765/](http://127.0.0.1:8765/) adresine gidin:
- **Challenge ayarları:** Toplam bütçeyi ve 15 taktik dizilişten birini seçerek sahaya geçin.
- **Doğal dil sohbeti:** Oyuncu arama, transfer, alternatif öneri veya taktik soruları sorun.
- **İşlem izi:** Keşfedilen araçları, çağrı sırasını, süreleri ve sonuçları anlık izleyip JSON olarak indirin.
- **Görsel indir:** Oluşturulan ilk 11 kadroyu PNG kadro kartı olarak dışa aktarın.

### 4. Terminal Modu

- **LLM ile etkileşimli sohbet:**
  ```powershell
  .\.venv\Scripts\python.exe src\agent.py
  ```
- **Tek seferlik istek veya özel bütçe:**
  ```powershell
  .\.venv\Scripts\python.exe src\agent.py --bos-kadro --butce 15000000 --istek "En az 75 reytingli üç sağ bek öner"
  ```
- **Çevrimdışı demo kipi (API anahtarı gerektirmez):**
  ```powershell
  .\.venv\Scripts\python.exe src\agent.py --demo
  ```

---

## Test Senaryoları ve Otomatik Testler

Sistemin araç keşfi, dinamik karar alma ve kural doğrulama davranışları canlı LLM + MCP oturumları ve 16 otomatik test ile doğrulanmıştır:

| # | Senaryo Türü | Örnek Kullanıcı İsteği | Çağrılan MCP Araçları | Beklenen Sonuç |
| :-: | :--- | :--- | :--- | :--- |
| 1 | Araçsız Yanıt | *"4-2-3-1'in 4-3-3'e göre avantajları neler?"* | `0 araç` | Taktik sorusu araç çağırmadan yanıtlanır. |
| 2 | Tek Araçlı Görev | *"En pahalı 3 sağ beki listeler misin?"* | `search_players` | Fiyat azalan sırayla 3 aday listelenir. |
| 3 | Çok Araçlı Transfer | *"Sol kanat için Barış Alper Yılmaz'ı alalım."* | `get_player_details` → `evaluate_squad_challenge` → `update_game_state` | Önizleme doğrulanır ve kadroya kaydedilir. |
| 4 | Ara Sonuca Göre Karar | *"Sağ beke 77+ reytingli bir oyuncu alalım."* | `evaluate_squad_challenge` → `find_alternatives` → `evaluate_squad_challenge` → `update_game_state` | Uygun aday bulunup bütçe içinde kaydedilir. |
| 5 | Engel & Geçersiz İstek | *"Sol beke 75+ al"* / *"10'a Lionel Messi al"* | `find_alternatives` / `get_player_details` | Hatalı hamle güvenle reddedilir, kadro korunur. |

Otomatik test paketini çalıştırmak için:

```powershell
.\.venv\Scripts\python.exe -m unittest -q
```

---

## Geliştirici Ekip

- **Murat Efe Nalbant**
- **Muhammet Emin Başar**
- **Fatih Korkmaz**
- **Yusuf Dünya**
