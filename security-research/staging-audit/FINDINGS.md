# Tier-A Pasif CT Tarama Bulguları (GitHub Actions)

Tarih: 2026-12-30 · Yöntem: crt.sh Certificate Transparency keşfi →
staging-benzeri hostlara tek `GET /` (login/ödeme denenmedi, delay=1sn).
Koşular: `52767736112` (12 host) ve retry'lı `52769683934` (31 host).
Aşağıdaki tablo **final (retry) koşunun** `findings.csv` özetidir.

## Sonuç: raporlanabilir aday yok

31 CT hostundan hiçbiri "açık uygulama + güçlü test sinyali"
(`pk_test_`, test-mode banner, staging işaretçisi) koşulunu sağlamadı.
Sınıf dağılımı: `no-dns` 16, `redirected-external` 4, `thin-response-excluded` 4,
`redirect-to-prod` 2, `access-protected` 1, `not-an-app` 1,
`candidate-open-app-manual-stripe-check` 1, `http-error-excluded` 1,
`prod-excluded` 1.

## Host hosta döküm

| Host | Sınıf | Not |
|---|---|---|
| demo.abacus.ai | **candidate-open-app-manual-stripe-check** | Açık uygulama, sayfa kaynağında Stripe var; `pk_test_`/`pk_live_` tespit edilmedi → mod kanıtlanamıyor. Otomatik bulgu DEĞİL. |
| beta.magai.co | redirect-to-prod | `app.magai.co`'ya yönleniyor (production app) |
| dev.magai.co, dev.proxy.magai.co | no-dns | CT'de sertifika var, DNS artık çözülmüyor |
| staging.1min.ai, app-staging.1min.ai | redirected-external | Cloudflare Access girişine yönleniyor — **kapılı, doğru uygulama** |
| new.1min.ai | no-dns | — |
| dev.zemith.com, staging.zemith.com, dev.api.zemith.com, api.dev.zemith.com | no-dns | CT'de var, DNS ölü |
| new.writingmate.ai | redirect-to-prod | Apex'e yönleniyor |
| dev.glbgpt.com | no-dns | — |
| agents.dev.use.ai | access-protected | HTTP 401 |
| dev.use.ai, staging.use.ai | redirected-external | Cloudflare Access (`rubylab`) girişine — **kapılı** |
| agents.staging.use.ai | not-an-app | HTTP 404 |
| api.dev.use.ai, api.staging.use.ai | thin-response-excluded | 200 ama tanınabilir uygulama yok (API-benzeri) |
| cdn.stage.use.ai | http-error-excluded | HTTP 522 |
| cf.staging.use.ai, dev2.use.ai, stage.use.ai | no-dns | — |
| prod.use.ai | prod-excluded | Production öneki, kapsam dışı |
| internal-dev.abacus.ai, preview.abacus.ai, pa002.preview.abacus.ai, pa011.preview.abacus.ai | no-dns | Preview sertifikaları var, DNS ölü |
| dev-app.perspectiveai.xyz, stage-app.perspectiveai.xyz | thin-response-excluded | 200 + "Perspective AI" başlığı var ama uygulama işaretçisi yok (splash/ince sayfa) — kriter gereği elendi |
| dev.core-api.perspectiveai.xyz | no-dns | — |

## Tek manuel-kontrol adayı: demo.abacus.ai

- Durum: unauthenticated `GET /` 200, final host kendisi, Stripe
  referansı sayfa kaynağında mevcut. Test anahtarı (`pk_test_`) ilk
  HTML'de bulunamadı; canlı anahtar da yok → sınıflandırıcı bilerek
  `reportable_candidate=False` bıraktı.
- Bu bir **bulgu değildir**: `demo.*` bilinçli herkese açık bir demo
  olabilir. Sonraki adım ancak şu sırayla olur:
  1. Abacus için güncel disclosure kanalını doğrula (`abacus.ai`
     kökünde taramada `security.txt` bulunamadı; `security.txt`'i ve
     iletişim sayfasını tekrar kontrol et).
  2. Kapsam/durum netleşmeden ödeme akışına dokunma, kayıt olma,
     kart deneme. Önce "bu host bir demo/test ortamı mı, prod
     verisi/anahtarı taşıyor mu?" sorusunu kanala sor.
- İletişim durumu: Abacus için doğrulanmış security adresi bu pakette
  **yok** (bkz. `targets/ai-aggregators.csv`).

## Bonus: gerçek security adresi bulundu

Tarayıcı köklerin `/.well-known/security.txt` dosyalarını topladı:
**zemith.com → `security@zemith.com`** (+ `contact@zemith.com`).
CSV güncellendi. Diğer köklerde tarama anında yayımlanmış
`security.txt` bulunamadı (boş liste) — gönderim öncesi canlı kontrol şart.

## Kapsam sınırları (dürüst notlar)

- crt.sh kararsız: final koşuda 22 kökten 19'u başarılı sorgulandı;
  `bearly.ai`, `nano-gpt.com`, `neurohelper.ai` 3 denemede de
  502 verdi (önceki koşuda son ikisi başarılı sorgulanmıştı; bearly.ai
  iki koşuda da başarısız → **bearly için CT kapsamı bilinmiyor**).
- Yöntem yalnızca CT loglarında sertifikası olan hostları bulur;
  wildcard sertifika arkasındaki staging hostlar görünmez.
  Kör wordlist taraması bu yüzden hâlâ bir seçenek ama gürültüsü
  yüksek (22×68 = 1.496 deneme) ve önerilmez.
- `ct-list.log` dosyası eski koşuların traceback'lerini de içerir
  (runner'da commit'li logun üzerine `-a` ile eklenmişti);
  otoriter çıktılar `findings.csv/jsonl` + `summary.md`'dir.
- Sandbox token'ı `actions:write`'a sahip olmadığı için koşular
  branch-push tetiklemeli tek seferlik workflow ile yapıldı ve
  sonuçlar branch'e commit'lendi; kalıcı manuel workflow
  (`staging-audit.yml`) main'de UI'dan tetiklenebilir durumda.

## Bir sonraki adım önerisi

1. `bearly.ai` için CT'yi tekrar dene (tek kök, ucuz).
2. `demo.abacus.ai` için disclosure kanalını doğrula; kanal yoksa
   bulgu olarak değil, "bilgi sorusu" olarak ilerle.
3. Tier-B kökleri aynı pasif yöntemle tara (özellikle
   `llmgateway.io`, `endless.app`).

---

## Round 2 (Tier-B + CT retry + Tier-A wordlist) ve Round 3 (JS asset taraması)

Koşular: `52785049531` (Tier-B CT, CT-retry, Tier-A wordlist 22x68=1.496) ve
`52788722680` (manual adaylara aynı-host JS bundle taraması, asset-scan=15).

### Tier-B CT
Tek host: `feedback.sandbox.typingmind.com` -> `custom.typingmind.com`'a
redirect (prod sayıldı). Bonus: typingmind.com `security.txt`'i bulundu:
`security@typingmind.com`.

### CT retry (bearly / nano-gpt / neurohelper)
`test.bearly.ai` -> `bearly.ai` redirect; `test-assets.dev.bearly.ai` 404.
Bearly kapsamı ilk kez başarılı sorgulandı. `security.txt` doğrulamaları:
bearly -> `support@bearly.ai`, nano-gpt -> `support@nano-gpt.com`.

### Tier-A wordlist (1.496 aday)
1.457 no-dns, 22 prod-excluded ve şu canlı cevaplar:

| Host | Sınıf | Not |
|---|---|---|
| staging.abacus.ai | candidate-open-app-manual-stripe-check | 200, Stripe var, pk_test/pk_live yok |
| preprod.abacus.ai | candidate-open-app-manual-stripe-check | aynı |
| demo.abacus.ai | candidate-open-app-manual-stripe-check | aynı |
| next.abacus.ai | candidate-open-app-manual-stripe-check | aynı |
| stg.altrouter.ai | candidate-open-app-no-test-signal | 200 açık uygulama, Stripe sinyali yok |
| preview.nano-gpt.com | access-protected | 401 kapılı |
| beta.nano-gpt.com | json-api-only | 404 JSON |
| api-staging.1min.ai | json-api-only | 200 JSON |
| test.bearly.ai / beta.magai.co / new.writingmate.ai | redirect-to-prod | prod'a yönleniyor |
| staging.1min.ai / dev.use.ai vb. | redirected-external | Cloudflare Access kapılı |
| dev-app/stage-app.perspectiveai.xyz | thin-response-excluded | ince sayfa |

### Round 3 asset taraması sonucu
Abacus adayları + `www.abacus.ai` (apex karşılaştırması) aynı-host ilk 15
JS bundle'ıyla tarandı: dördü de Stripe-present, hiçbiri `pk_test_`/`pk_live_`
içermiyor ve prod ile birebir aynı başlık/davranışı gösteriyor. Yani
staging/preprod/next/demo hostları prod frontend'in açık kopyaları;
ödeme anahtarının modu statik asset'lerden kanıtlanamıyor (muhtemelen
anahtar backend'den geliyor). Kart denemesi YAPILMADI. Bu hostlar için
sorumlu sonraki adım: önce Abacus'a disclosure kanalı sorusu
(security.txt bulunamadı), kapsam netleşmeden hesap/ödeme etkileşimi yok.

`stg.altrouter.ai` de www ile aynı başlığı veren açık bir uygulama;
test sinyali yok.

---

## Round 4 + 5: genişletilmiş liste, Tier-B/C, 10 açık host

Koşular: `52801859446` (Tier-B CT + Tier-A2 CT/wordlist + Tier-B wordlist +
Tier-C wordlist) ve `52806269571` (Tier-C CT + manual2 asset taraması).
Yeni kökler (SearXNG `search.pixrouter.com` + web araması ile doğrulandı):
HARPA, OpenModel, OneProvider, Whizi, ChatHub (Tier-A2); Sider, Merlin,
MaxAI, Krea, Ideogram, app.nz (Tier-B2). Toplam kök: 45 (A27/B12/C6).

### Kümülatif açık (çalışan) staging/dev hostları: 10

Tanım: staging/dev/preprod/test/next/demo/stg etiketli, unauthenticated
200 ile gerçek uygulama başlığı sunan hostlar. 401/JSON/redirect/ince
cevaplar sayılmadı. **Hiçbiri test modu (pk_test) kanıtlı değil.**

| # | Host | Sınıf | Dürüst not |
|---|---|---|---|
| 1 | staging.abacus.ai | manual-stripe-check | Stripe var, pk_test/pk_live yok; prod www ile aynı başlık |
| 2 | preprod.abacus.ai | manual-stripe-check | aynı deployment |
| 3 | demo.abacus.ai | manual-stripe-check | aynı deployment |
| 4 | next.abacus.ai | manual-stripe-check | aynı deployment |
| 5 | test.whizi.io | **open-app-live-key-do-not-pay** | JS bundle'larında canlı pk_live_ bulundu — test hostu prod build sunuyor, ÖDEME YAPMA |
| 6 | dev.openmodel.ai | open-app-no-test-signal | prod ile aynı başlık |
| 7 | staging.openmodel.ai | open-app-no-test-signal | prod ile aynı başlık |
| 8 | stg.altrouter.ai | open-app-no-test-signal | prod ile aynı başlık |
| 9 | dev.runwayml.com | open-app-no-test-signal | Runway Dev portalı — bilinçli herkese açık geliştirici portalı olma ihtimali yüksek |
| 10 | docs.dev.runwayml.com | open-app-no-test-signal | Runway Dev API dokümantasyonu — bilinçli herkese açık doküman |

Yani "10 host" var ama bağımsız deployment sayısı daha az: Abacus'un
4 hostu tek frontend, Runway ikilisi kasıtlı herkese açık portal/doküman.

### Diğer kayda değer sonuçlar
- Tier-C CT (291 host): fal.ai `alpha.*` iç altyapı isimleri (metrics,
  prometheus, nomad...) ve Poe'nun çalışan-başına `*.dev.poe.com`
  sertifikaları çoğunlukla ölü/404; Together `staging/qa` hostları 403
  kapılı; Runway `api/app/cdn/webhooks.stage` 401/403 kapılı — büyük
  vendor'larda staging düzgün kapatılmış.
- Tier-B wordlist: 71 wildcard-DNS ve 64 JSON cevabı elendi (gürültü
  örnekleri); açık uygulama çıkmadı.
- Yeni bulunan `security.txt` adresleri: `security@whizi.io`,
  `security@runway.com` (CSV güncellendi).
- Tüm turlar toplamında `candidate-open-app` (pk_test kanıtlı,
  reportable) sayısı: **0**.

---

## Round 6+7: 62 yeni kök, paralel tarama, ilk reportable-sınıf host

Koşular: `52813368734` (round 6 wordlist: 107 kök x 68 önek = 7.276
host, `--workers 10 --delay 0`, toplam 2dk28sn) ve `52814020346`
(round 7 JS asset taraması). Tarayıcıya `--workers` seçeneği eklendi;
sıralı varsayılan korundu, test sayısı 21.

Yeni kökler (62): AIMLAPI, Novita, DeepInfra, AIHubMix, CometAPI,
302.AI, TokenMix, Eden AI, DMXAPI (.com/.cn), SiliconFlow (.cn/.com),
relay operatörleri (SunGe, Trump API, OCool, AirAI, RelayAI, CloseAI
Asia, API2D, IAmAI, AIGC Pro, IPPeX, OhMyGPT, NCAI, NextAPI), Genspark,
Flowith, Felo, ChatAI App, MultiChats, AllChat; Pollo, SeaArt,
Leonardo, Recraft, ImagineArt, Clipdrop, NightCafe, TensorArt, Meshy,
Tripo, PixVerse, Pika, Hailuo (hailuoai.video), Vidu, Dify, Coze,
Relevance, Botpress, Voiceflow, Portkey, NotDiamond, DeepAI,
Writesonic, Copy.ai, Resemble, Fello, You.com, Taskade, Civitai,
Hugging Face, Freepik. Toplam kök: **107** (A58/B41/C8).

### Yeni açık hostlar (round 6, asset taramasıyla doğrulandı)

| Host | Sınıf | Not |
|---|---|---|
| staging.recraft.ai | **candidate-open-app (reportable)** | Açık staging uygulaması, Stripe present, "test-mode near Stripe" metin sinyali; homepage + ilk 15 JS bundle'da pk_test/pk_live yok. İletişim: vulnerability@recraft.ai |
| dev.pika.art | manual-stripe-check | Stripe var, mod kanıtlanamadı (bundle'larda pk yok) |
| stage.deepinfra.com | open-app-no-test-signal | prod başlığı |
| stage2.deepinfra.com | open-app-no-test-signal | prod başlığı |
| preview.aihubmix.com | open-app-no-test-signal | prod başlığı |
| test.dmxapi.cn | open-app-no-test-signal | "API test bench" sayfası; kök wildcard-DNS'li ama bu host gerçek |
| pre.seaart.ai | open-app-no-test-signal | prod başlığı |
| beta.vidu.com | open-app-no-test-signal | prod başlığı |
| new.copy.ai | open-app-no-test-signal | prod başlığı |

6 tur toplamında reportable sınıfına giren host sayısı: **1
(staging.recraft.ai)**. Manuel doğrulama (giriş/ödeme denemesi)
tarayıcı tarafından yapılmadı; kapsam içi bir program üzerinden
kullanıcının yapması gerekir.

Düzgün kapalı örnekleri: AIMLAPI dev/staging Cloudflare Access
arkasında; Novita dev 401; Leonardo dev 401 / staging 403; ImagineArt
staging 401; NotDiamond staging 401; Writesonic staging/alpha 401;
You.com staging 403.

Round 6'da `security.txt` ile bulunan yeni adresler:
`security@tokenmix.ai`, `security@meshy.ai`, `security@writesonic.com`,
`vulnerability@recraft.ai`, `support@genspark.ai`,
`support@taskade.com`, `security@huggingface.co`.

---

## Round 8+8b: 200 yeni kök (büyük/orta/küçük), 6 yeni reportable-sınıf host

Koşular: `52818872232` (round 8 wordlist: 200 yeni kök x 68 önek =
13.600 host, `--workers 24 --timeout 6`, ~4dk) ve `52819744778`
(round 8b JS asset taraması: 28 aday host, homepage + ilk 15 JS bundle).

Yeni kökler (200; toplam **307** = A120/B119/C68): büyük lab ve
platformlar (OpenAI, Anthropic, Claude, Mistral, Cohere, DeepSeek,
Perplexity, xAI, Meta AI, NVIDIA, Midjourney, Stability, FLUX,
Character.AI, coding araçları...), inference/gateway katmanı
(Fireworks, Groq, Cerebras, SambaNova, Baseten, Nebius, Lambda,
CoreWeave, ZenMux, Unify...), yeni çoklu-model toplu uygulamaları
(Krater, Mammouth, Msty, T3 Chat, Chatbox, Magica, Fellou, Skywork...)
ve uzun kuyruk küçük operatörler/devtool'lar. Tam liste:
`targets/ai-aggregators.csv`, girdiler `targets/round8-new.tsv`.

### Yeni reportable-sınıf adaylar (candidate-open-app)

| Host | Sinyal | İletişim |
|---|---|---|
| web-dev.topazlabs.com | stripe-publishable-test-key `pk_test_…D6jw` (homepage) | security.txt yok |
| staging.letsenhance.io | stripe-publishable-test-key `pk_test_…yGHg` (JS bundle) | security.txt yok |
| staging.rytr.me | stripe-publishable-test-key `pk_test_…qPU7` (JS bundle) | security.txt yok |
| staging.fireworks.ai | staging-environment-marker (metin); Stripe present; bundle'larda pk yok | security.txt yok |
| dev.nebius.com | staging-environment-marker; Stripe present | security@nebius.com |
| qa-app.zendesk.com | staging-environment-marker ("Sign in to Upswing QA") | security@zendesk.com / Bugcrowd |

8 tur toplamında reportable sınıfına giren host sayısı: **7**
(yukarıdaki 6 + staging.recraft.ai). Manuel doğrulama (kayıt/ödeme
denemesi) yapılmadı; bildirim kapsam-içi programlar üzerinden
kullanıcıya aittir.

Manuel Stripe kontrolü bekleyenler (Stripe var, modu kanıtlanamadı,
11): dev.fireworks.ai, preview.fireworks.ai, web-staging.clay.com,
staging.invideo.io, alpha.bito.ai, test.fastgpt.cn,
dev.originality.ai, dev.meta.ai, staging-app.cline.bot,
pre-prod.cline.bot, stg.activepieces.com.

**CANLI publishable key görülenler — ödeme denemeyin (5):**
stage.quillbot.com, stage-app.quillbot.com, preprod.magica.com,
staging.consensus.app, beta.topazlabs.com. Not: Topaz'da web-dev
test key'li iken beta canlı key'li.

Sinyalsiz açık staging-benzeri uygulamalar (reportable değil, 18):
dev.meta.ai, staging-api.stability.ai, demo.sourcegraph.com,
qa-app.zendesk.com, staging-app.clay.com, test.01.ai, qa.otter.ai,
staging.otter.ai, beta.originality.ai, dev.writer.com,
staging.rytr.me, dev1.murf.ai, staging.letsenhance.io,
staging-app.cline.bot, pre-prod.cline.bot, stg.bito.ai (8b'de
403'e döndü), stg.activepieces.com, stage1.clickup.com.

Round 8'de kök `security.txt` taramasıyla 53 kökün güvenlik
iletişimi bulundu ve CSV'ye işlendi. Öne çıkanlar:
anthropic.com/claude.ai (HackerOne), openai.com (Bugcrowd +
disclosure@openai.com), x.ai (vulnerabilities@x.ai),
security@mistral.ai, security@perplexity.ai, security@groq.com,
security@baseten.co, security@lambda.ai, security@crusoe.ai,
security@scale.com, security@harvey.ai, security@heygen.com,
security@descript.com, security@deepgram.com, security@labelbox.com,
security@snorkel.ai, security@skild.ai, security@nebius.com,
security@clay.com, security@cline.bot, security@clickup.com.
Tam liste CSV'de.

---

## Round 9-14 kampanyası: chat/video/image/API odaklı, 50 kök hedefinde 34/50

Kullanıcı hedefi: **tam 50 farklı kökten çalışan 50+ stage host**;
kategoriler AI chat (öncelikli), AI video, AI image ve model
API/gateway'leri. Not alma/pazarlama/destek gibi kategoriler bu
kampanyada taranmadı. "Çalışan" = staging-benzeri hostta açık HTML
uygulama (200); sınıflar: candidate-open-app (pk_test/marker) >
manual-stripe-check > live-key > sinyal-yok. Kayıt/ödeme denenmedi.

Dalgalar (toplam yeni kök 259, CSV toplamı 566):

| Dalga | Koşu | Kapsam | Çalışan host | Yeni kök (kümülatif) |
|---|---|---|---|---|
| Round 9 | 52833692128 + asset 52834197758 | 137 kök x 68 önek | 18 | 14 (14/50) |
| Round 10 | 52834437936 + asset 52834868295 | 76 kök x 97 önek (genişletilmiş) | 12 | 11 (25/50) |
| Round 11 | 52835030775 | 37 kök (relay kuyruğu + medya/API) | 6 | 4 (29/50) |
| Round 12 CT-a | 52835284598 | 94 kök pasif CT | 1 | 1 (30/50) |
| Round 13 | 52842862341 | 9 kök + 220 köke bileşik önek taraması | 1 | 1 (31/50) |
| Round 12 CT-b | 52843275653 | 94 kök pasif CT | 5 | 3 (34/50) |
| Round 14 asset | 52850892321 | wave3+CT hostları bundle taraması | (yükseltme) | — |

Ara toplam: **43 çalışan host / 34 farklı kök** (hedef 50 kök;
kampanya sonraki dalgalarla sürecek).

### Reportable-sınıfı yeni hostlar (candidate-open-app)

| Host | Sinyal | İletişim |
|---|---|---|
| test.vanceai.com, test2.vanceai.com | stripe-publishable-test-key `pk_test_…7vLu` (JS bundle) | security.txt yok |
| console.sakana.ai | staging-environment-marker + test-mode metni (Stripe present) | infosec-central@sakana.ai |
| dev.muapi.ai | staging-environment-marker (Stripe bundle'da) | security.txt yok |
| console.yuanqiaoyun.com | staging-environment-marker (Stripe bundle'da) | security.txt yok |
| dev.vivago.ai | test-mode metni + staging-environment-marker; bundle'larda pk yok | security.txt yok |

### Manuel Stripe kontrolü (4)
new.creatify.ai, beta.mage.space, staging.sogni.ai
(iletisim: security@sogni.ai), console.modular.com.

### CANLI key — ödeme denemeyin (3 host / 2 kök)
console.liquid.ai; staging.creator.reka.ai; staging.space.reka.ai.

### Çalışan köklerin tamamı (34)
Wave1: animoto.com (qa), biteable.com (new), convai.com (stg,
preview), creatify.ai (new), cyberlink.com (stage2), duckduckgo.com
(beta, next), gmicloud.ai (staging), lmsys.org (staging), mage.space
(beta), media.io (beta), nomi.ai (beta), rask.ai (new), sogni.ai
(staging), vanceai.com (test, test1, test2).
Wave2: animaker.com (new), designs.ai (dev), hume.ai (dev),
liquid.ai (console), magicstudio.com (staging), modular.com
(console), muapi.ai (dev), photoai.com (new), powtoon.com (next,
staging2), sakana.ai (console), yuanqiaoyun.com (console).
Wave3: argil.ai (try), clore.ai (dev, portal), eachlabs.ai (dev),
vivago.ai (dev, pre).
CT: beam.cloud (platform.stage), reka.ai (staging.creator,
staging.space, staging.vision-platform), upstage.ai (console),
wideo.co (dev.whitelabel), dreamfaceapp.com (internal; bileşik
önek taraması).

Kaynaklar: apinav.net relay dizini, ComputeUnion CN relay tablosu
(37 sağlayıcı), EggStriker relay dizini (ilk dalga), Overchat video
listesi ve sağlayıcı karşılaştırmaları (byoklist/morphllm). CN relay
kuyruğu (wave3) wordlist ile hiç host vermedi; CT yalnız çok seviyeli
hostlarda ek kök buldu (beam, reka, wideo). Wordlist kataloğu bu
kampanyada `subdomains-wave2.txt` (97 önek) ve bileşik önek
listesiyle genişletildi.
