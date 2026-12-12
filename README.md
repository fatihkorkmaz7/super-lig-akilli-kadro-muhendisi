# Süper Lig Akıllı Kadro Mühendisi

BYM452 Doğal Dil İşleme dersi kapsamında geliştirilen, **MCP (Model Context Protocol)** tabanlı Agentic AI sistemi. Kullanıcı; seçtiği taktik diziliş ve bütçe doğrultusunda 11 kişilik Süper Lig kadrosu kurar, doğal dille transfer, oyuncu önerisi ve bütçe işlemleri yapar.

Agent, beş işlevsel aracı ayrı bir MCP sunucusundan (`src/mcp_server.py`) çalışma anında keşfeder; araçlardan dönen sonuçlara göre sonraki adıma dinamik olarak karar verir.

## Proje Yapısı

```text
Proje/
├── src/          # agent.py, demo.py, evren.py, game.py, gui.py, mcp_server.py
├── data/         # super_lig_guncel_2026-12-12.csv
├── tests/        # test_mcp.py
├── web/          # index.html, style.css, app.js, favicon.svg, bot-avatar.svg
├── README.md
└── requirements.txt
```

## Kurulum ve Başlatma

Python 3.11 veya daha yeni bir sürümle proje klasöründe sanal ortamı kurup bağımlılıkları yükleyin (sanal ortam kuruluysa ilk iki satırı atlayabilirsiniz):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 1. Web Arayüzü (Önerilen)

```powershell
.\.venv\Scripts\python.exe src\gui.py
```

Tarayıcıdan [http://127.0.0.1:8765/](http://127.0.0.1:8765/) adresini açın:
- **Challenge ayarları:** Toplam bütçeyi ve **15 taktik dizilişten** (`4-2-3-1`, `4-3-3`, `4-4-2`, `3-5-2`, `5-3-2` vb.) birini seçin.
- **Kadroyu tamamla:** Boş mevkileri bütçeye uygun şekilde tek tek arar, doğrular ve sahaya kaydeder.
- **Saha etkileşimi:** Mevkilere tıklayarak AI asistana doğrudan soru sorabilir, dolu oyuncuların üzerindeki `×` ile yuvayı temizleyebilirsiniz.
- **Görsel indir & Paylaş:** Kurduğunuz ilk 11’i stadyum temalı PNG görseli olarak indirebilir veya paylaşabilirsiniz.
- **İşlem izi:** Keşfedilen MCP araçlarını, her araç çağrısının girdisini, sonucunu ve süresini canlı izleyip JSON olarak dışa aktarabilirsiniz.

### 2. Terminal Modu

- **Demo kipi (API anahtarı gerektirmez):**
  ```powershell
  .\.venv\Scripts\python.exe src\agent.py --demo
  ```
- **LLM ile doğal dil kipi:**
  ```powershell
  .\.venv\Scripts\python.exe src\agent.py
  ```
  Boş kadro ve özel bütçe için `--bos-kadro --butce 30000000`, tek seferlik istek için `--istek "En az 70 reytingli üç sağ bek öner"` parametrelerini ekleyebilirsiniz.

## MCP Araçları ve Karar Akışı

| MCP Aracı | Görevi |
| --- | --- |
| `search_players` | Ad, mevki, kulüp, yaş, fiyat ve reytinge göre aday arar. |
| `get_player_details` | Oyuncunun yaşı, reytingi, piyasa değeri ve sakatlık bilgisini getirir. |
| `evaluate_squad_challenge` | Geçerli kadroyu veya önerilen değişikliği kurallar açısından önizler. |
| `find_alternatives` | Satılacak oyuncunun açtığı bütçeyi de hesaba katarak uygun adayları sıralar. |
| `update_game_state` | Hamleyi yeniden doğrular ve geçerliyse tek işlemde kaydeder. |

## Örnek Senaryolar

| İstek | Beklenen Davranış |
| --- | --- |
| Oyun kuralları neler? | Araç çağırmadan doğrudan kural özeti |
| Üç sağ bek önerisi | Tek `search_players` çağrısı |
| Eren Tozlu’yu al | Oyuncu detayı, önizleme ve kayıt |
| En az 70 reytingli ve bütçeye uygun sağ bek al | Pahalı adayın reddi, alternatif arama ve yeniden değerlendirme |
| Olmayan oyuncu | Anlaşılır `OYUNCU_BULUNAMADI` sonucu |

Oyuncu havuzu `data/super_lig_guncel_2026-12-12.csv` dosyasından yüklenir.

## Evren API Yapılandırması

Proje kökündeki `.env` dosyası `EVREN_API_KEY`, `EVREN_BASE_URL`, `EVREN_MODEL_CHAIN` ve `EVREN_MAX_TOKENS` değerlerini okur. Model sırası virgülle ayrılır ve hem web arayüzü hem terminal tarafından kullanılır. Evren ayarı bulunmayan kurulumlarda `OPENAI_API_KEY`, `OPENAI_BASE_URL` ve `OPENAI_MODEL` üzerinden OpenAI uyumlu sağlayıcı kullanılabilir. `.env` dosyası `.gitignore` ile gizli tutulur.

## Otomatik Testler

MCP entegrasyonu, araç keşfi ve kayıt kurallarını doğrulamak için:

```powershell
.\.venv\Scripts\python.exe -m unittest -q
```
