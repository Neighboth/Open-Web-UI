# AI Staging Ortamı Denetimi — Araştırma Paketi

> **Önce dürüst çerçeve.** Bu paket, staging/test ortamı bulma işini
> **sorumlu güvenlik araştırması** kurallarıyla yapacak şekilde hazırlandı:
> bu ortamdan (sandbox) yüzlerce üçüncü taraf siteye aktif tarama
> *yapılmadı* ve yapılamaz — sandbox'ın dış interneti kısıtlı
> (yalnızca GitHub/npm/PyPI) ve yetkisiz hedeflere probing yapmak hem
> hukuken riskli hem de bug-bounty kapsamı dışında sonuç vermez.
> Bunun yerine: (1) web aramasıyla aday AI aggregator'ları ve her birinin
> doğrulanabilen bildirim kanallarını topladım, (2) istediğin subdomain
> listesini birebir + eklemelerle dosyaya koydum, (3) `401 / JSON /
> redirect / access-denied / bozuk cevap` gibi **bildirilemez** cevapları
> otomatik eleyen, sadece `GET /` yapan nazik bir tarayıcı ve
> (4) manuel onay kapılı bir GitHub Action yazdım.
> Tarayıcıyı **kendi domainlerinde veya bug-bounty kapsamındaki
> hedeflerde** çalıştır; bulduğun adayı rapor şablonuyla bildir.

---

## 1. "GPT Ada, Claude Mythos bile var, her model tek sitede" ipucu ne anlama geliyor?

Arama sonuçları bu iki modelin de **halka açık olmadığını** gösteriyor:

- **GPT-Ada**, OpenAI Voyager kapsamında davetli/önizleme erişimiyle
  sunuluyor; genel API fiyatıyla herkese açık değil:
  <https://openai.com/index/voyager/> ve
  <https://venturebeat.com/technology/openai-unveils-powerful-new-model-gpt-ada-for-math-chip-and-game-design-but-only-available-to-selected-enterprises-in-new-voyager-program>
- **Claude Mythos**, Anthropic'in doğrulamalı programlarına (ör. Cyber
  Verification Program) kayıtlı kuruluşlara açık; OpenRouter'da listelenmesi
  bile **kendi provider anahtarınızı (BYOK) getirmenizi** gerektiriyor:
  <https://platform.claude.com/docs/en/models/mythos-5/overview.md> ve
  <https://openrouter.ai/anthropic/claude-mythos-5.1>

Yani "neredeyse her model tek sitede" diye gördüğün şey büyük ihtimalle:

1. **OpenRouter / NanoGPT / WaveSpeedAI / fal.ai tarzı bir aggregator**
   (yüzlerce chat + resim + video modeli, tek bakiye, tek API/UI) — aşağıda
   liste var; veya
2. **Model isimlerini pazarlama için listeleyen bir wrapper site**
   (ör. arama sonucunda çıkan `mythos5.app`, "Mythos'u sarıyoruz" diyor —
   bu, o modele gerçekten eriştiği anlamına *gelmez*). Model listesi
   görmek kanıt değildir; staging iddiası için gereken kanıt,
   §4'teki test-ortamı sinyalleridir.

Aggregator karşılaştırmalarına göre öne çıkan sayılar:

- **OpenRouter** — 600+ model, 80+ provider; herkese açık model API'sinde
  736 kayıt, 68 resim ve 30 video modeli.
- **NanoGPT** — 993 model (599 metin / 216 resim / 170 video / 8 3D,
  57 provider) tek bakiyeden, karta/crypto'ya komisyonsuz yükleme.
- **fal.ai** — 1.500+ üretici medya modeli (resim/video/ses/3D); LLM'ler
  OpenRouter üzerinden.
- **WaveSpeedAI** — 1.000+ medya modeli + GPT/Claude/Gemini dahil 100+
  LLM, tek OpenAI-uyumlu uç.

Kaynaklar: 2026-11-30 tarihli aggregator karşılaştırması (dev.to) ve
NanoGPT'nin kendi blogu (21 Eylül 2026 sayımı) —
ayrıntılar `targets/ai-aggregators.csv` içinde, satır satır.

## 2. Bildirim (disclosure) adresleri — bulunan / bulunamayan

| Hedef | Bulunan kanal | Kaynak / not |
|---|---|---|
| openrouter.ai | `security@openrouter.ai` | `/.well-known/security.txt`'e atıf yapan GitHub issue'su (#85). Göndermeden önce canlı `security.txt`'i *yeniden doğrula*. |
| nano-gpt.com | `contact@nano-gpt.com` | Terms of Service (ayrıca `support@`, `legal@`). Ayrı `security@` bulunamadı — `contact@`'a "disclosure kanalı nedir?" diye sor; varmış gibi varsayma. |
| fal.ai | `support@fal.ai` | Terms (ayrıca `legal@fal.ai`, `safety@fal.ai`). Ayrı `security@` bulunamadı. |
| wavespeed.ai | `support@wavespeed.ai` | Privacy Policy iletişim bölümü. Ayrı `security@` bulunamadı. |
| together.ai | HackerOne: `hackerone.com/together_ai` | `/.well-known/security.txt` kaydı (2025-06-04 arşivi). Canlısını doğrula. |
| replicate.com | **Bulunamadı** — `security.txt` / Cloudflare disclosure kontrol et | Cloudflare'a geçiş 2026 başında tamamlandı (WaveSpeed blogu). Adres uydurma. |
| crazyrouter.com | **Bulunamadı** — `security.txt` kontrol et | — |
| poe.com | **Bulunamadı** — `security.txt` kontrol et | — |
| perspectiveai.xyz | **Bulunamadı** — `security.txt` kontrol et | — |
| endless.app | **Bulunamadı** — `security.txt` kontrol et | — |
| mythos5.app | **Bulunamadı** — doğrulanmamış wrapper | Model iddiası kanıt değildir. |
| anthropic.com *(model sahibi, aggregator değil)* | `bugbounty@anthropic.com` + HackerOne | Anthropic Bug Bounty sayfası. |
| openai.com *(model sahibi)* | (özel disclosure maili / Bugcrowd — güncel sayfadan doğrula) | Bu aramada doğrulanmış adres alınmadı; uydurmadım. |

Tarayıcı her kök domain için `/.well-known/security.txt` (RFC 9116)
dosyasını bir kez çekip `Contact:` satırlarını sonuçlara yazar — güncel
adres tahmin etmekten iyidir. Şablonda `support@`'a "bu bir güvenlik
bildirimi, lütfen security ekibine iletin" diye başlamak routing'i hızlandırır.

## 3. Subdomain listesi (birebir istediklerin + eklemeler)

`wordlist/subdomains.txt` — ilk 33 satır senin listen, aynen:

```
dev, dev1, dev2, test, testing, test1, test2, qa, qa1, qa2, staging,
stage, stg, preprod, pre, prod, preproduction, preview, prerelease,
sandbox, demo, app-dev, web-dev, app-test, web-test, app-staging,
web-staging, beta, alpha, uat, next, staging-app, poc
```

Eklemeler (sadece staging-benzeri, gürültüyü şişirmemek için):
`dev3, test3, qa3, staging1/2, stage1/2, stg1/2, preprod1, preview1,
beta1, alpha1, uat1, sandbox1, demo1, poc1, new, app-stage, web-stage,
api-dev, api-staging, api-test, api-stage, dev-app, test-app, qa-app,
stage-app, staging-web, staging-api, pre-prod, preproduction1, try-out,
internal-dev, internal-staging`

Not: `prod` listeninde olduğu için dosyada duruyor ama tarayıcı onu her
zaman `prod-excluded` olarak işaretler — production asla "staging"
raporu olmaz.

## 4. Hangi cevaplar elenir, hangisi adaydır? (senin kriterlerin)

Tarayıcı her aday için **tek `GET /`** yapar (login yok, ödeme yok, path
fuzz yok) ve şöyle sınıflandırır:

| Sınıf | Anlamı | Raporlanır mı? |
|---|---|---|
| `no-dns` | Host çözülmüyor | Hayır |
| `wildcard-dns-suppressed` | Rastgele uydurma önek de aynı cevabı veriyor (wildcard DNS) | Hayır |
| `prod-excluded` | `prod` vb. production öneki | Hayır |
| `redirect-to-prod` / `redirected-external` | Ana siteye/başka hosta yönleniyor | Hayır |
| `access-protected` | 401/403, Basic-auth, "access denied", CDN challenge | Hayır |
| `json-api-only` | JSON API cevabı, web uygulaması yok | Hayır |
| `not-an-app` | 404, parked domain, varsayılan nginx/Apache sayfası | Hayır |
| `http-error-excluded` / `thin-response-excluded` | Diğer hatalar / 200 ama uygulama değil | Hayır |
| `candidate-open-app-no-test-signal` | Açık uygulama var ama test-ortamı sinyali yok | Hayır (gözlem olarak listelenir) |
| `candidate-open-app-manual-stripe-check` | Açık uygulama + Stripe var, modu sayfa kaynağından kanıtlanamıyor | Otomatik hayır — kapsam içiysen manuel kontrol (§5) |
| `open-app-live-key-do-not-pay` | Açık uygulama ama **canlı** `pk_live_` anahtarı görünüyor | Hayır — bu production'dır, dokunma |
| **`candidate-open-app`** | Açık uygulama + güçlü test sinyali (`pk_test_` maskeli, test-mode banner'ı, staging ortam işaretçisi) | **Evet — manuel doğrulama adayı** |

## 5. Stripe test modu manuel doğrulaması (kapsam içiysen)

Tarayıcı bilerek ödeme *denemez*. Kapsam içi bir hedefte, kendi test
hesabınla ve minimum PoC ile şunu kanıtlarsın:

1. Hostun erişim kapısı olmadığını ekran görüntüsüyle belgele
   (oturumsuz ana sayfa + giriş ekranı).
2. Test modunu kanıtla: sayfa kaynağındaki **maskelenmiş** `pk_test_…`
   anahtarı ve/veya "test mode" banner'ı ekran görüntüsü. (Publishable
   anahtar zaten herkese açıktır; raporun kalbi anahtarın kendisi değil,
   *staging uygulamasının internete açık olması* + açık kayıt/premium
   model erişimidir — şablonda bunu dürüstçe yaz.)
3. Kendi hesabınla kaydol, checkout'un test modunda olduğunu göster.
   **Premium model kredisini minimumun ötesinde harcama**, başka
   kullanıcının verisine dokunma, PoC anında dur.
4. `templates/report-template.md`'yi doldur, §2'deki kanala gönder,
   onay bekle; düzeltmeyi kendin tekrar test etmeyi teklif et.
5. Süre: en az 45–90 gün gizlilik, yazılı onay olmadan kamuya açma.

## 6. Çalıştırma

```bash
# 1) Önce aday listesini gör (ağ trafiği SIFIR):
python3 security-research/staging-audit/scanner/staging_audit.py \
  --wordlist security-research/staging-audit/wordlist/subdomains.txt \
  --targets  security-research/staging-audit/targets/ai-aggregators.csv \
  --dry-run-list

# 2) Canlı koşu (sadece sahip olduğun / kapsam içi domainlerle):
STAGING_AUDIT_CONTACT="sen@ornek.com" \
python3 security-research/staging-audit/scanner/staging_audit.py \
  --wordlist security-research/staging-audit/wordlist/subdomains.txt \
  --targets  senin-hedeflerin.txt \
  --delay 2 --max-requests 200 \
  --confirm-authorized-scope
# Çıktı: results/findings.jsonl + findings.csv + summary.md
```

Kendi hedeflerin için `targets/` altına düz metin dosya
(satırda bir domain) koyabilirsin; CSV'de `domain` sütunu yeterlidir.

GitHub Action (`.github/workflows/staging-audit.yml`):

- Tetikleyici: **yalnızca manuel** (`workflow_dispatch`), schedule yok.
- `confirm_authorized` kutucuğu işaretlenmezse job çalışmaz.
- `dry_run` varsayılanı **true** (ağ yok); canlı koşu `delay=2sn`,
  üst sınır input ile (varsayılan 200 istek).
- Sonuçlar artifact olarak yüklenir. GitHub'ın paylaşımlı runner'larından
  tarama yapmak bazı programların koşullarına aykırı olabilir; emin
  değilsen kendi makinen/VPS'inden koş.
- İpucu: repo değişkeni `STAGING_AUDIT_CONTACT` tanımlarsan User-Agent'a
  iletişim adresin girer — site sahibi sana ulaşabilir.

## 6b. Tier mantığı, pasif CT keşfi ve Actions'ta koşu (v2)

Büyük vendor'lar (OpenRouter, fal, Together, Replicate/Cloudflare, Poe,
Runway) staging'i açık bırakmaz — haklı itiraz üzerine liste
**küçük ekiplere kaydırıldı** (`targets/ai-aggregators.csv`, `tier` sütunu):

- **Tier A (22 kök, `targets/tier-a.txt`):** küçük wrapper/reseller'lar —
  AskAnyModel (Vercel host + Stripe ödeme, privacy policy'sinde yazıyor),
  Bearly, Zemith, Overchat, Magai, ChatLLM (Abacus), 1min.AI, Writingmate,
  GlobalGPT, Monica, Use.ai, Flux1, Crazyrouter, MartLLM, KeelRouter,
  Wokey, AltRouter, EasyAI, NanoGPT, Perspective AI, mythos5.app
  (doğrulanmamış), NeuroHelper. Gerekçe: tek/az kişilik ekip, self-serve
  Stripe/crypto kayıt, Next.js/Vercel tarzı altyapı, kurumsal security
  sayfası yok — staging/preview unutma olasılığı en yüksek segment bu.
- **Tier B (6 kök):** Endless, LLMGateway, Higgsfield, TypingMind (BYOK),
  Requesty, WaveSpeedAI.
- **Tier C (6 kök):** OpenRouter, fal, Together, Replicate, Poe, Runway —
  sadece pasif CT listesinde kontrol grubu olarak dururlar.

**Kör wordlist brute-force yerine pasif keşif:** Tier-A ile wordlist
çarpımı 22×68 = 1.496 aday eder; bunun çoğu boşuna gürültüdür. Onun
yerine tarayıcı artık `--mode passive-ct-list`: her kök için crt.sh
(Certificate Transparency) sorgusu atar, CT loglarında sertifikası
geçen ve etiketi staging-benzeri olan hostları listeler (*hedefe hiç
dokunmadan*). `--mode passive-ct-check` ise sadece o keşfedilen
hostlara tek bir `GET /` yapar ve §4'teki sınıflandırmayı uygular.

GitHub Actions'ta (web erişimi sandbox'tan farklı olarak açık):

1. `.github/workflows/staging-audit.yml` → **Run workflow**, mode seç:
   - `dry-run-list` — ağ yok, sadece liste (varsayılan).
   - `passive-ct-list` — crt.sh'den Tier-A staging hostları (artifact:
     `ct-candidates.txt/json`). Hedefe dokunmaz.
   - `passive-ct-check` (+ `confirm_authorized` kutucuğu) — keşfedilen
     hostlara tek GET; sonuçlar `findings.jsonl/csv` + `summary.md`
     artifact olarak gelir.
   - `wordlist-check` — eski tahmin modu; gürültülü, önerilmez.
2. Önce `passive-ct-list` koş, listeyi gözden geçir, *sonra* kapsam içi
   olduğunu onaylayarak `passive-ct-check` koş.
3. Aday (`candidate-open-app`) çıkarsa §5'teki minimum PoC ile manuel
   doğrula; şablonla bildir.

> Not: `workflow_dispatch` için workflow dosyası bu branch'te push'lu
> olmalı; Actions ekranında branch seçimine dikkat et.

## 7. Testler

```bash
cd security-research/staging-audit/scanner
python3 -m unittest test_staging_audit -v
```

Sınıflandırıcının tüm eleme kovaları (401 JSON, redirect, access page,
wildcard, prod) ve tek raporlanabilir kovası çevrimdışı fixture'larla test edilir.

---

*Durum özeti: bu pakette **doğrulanmış bir staging açığı listesi yok** —
çünkü yetkisiz canlı tarama yapmadım ve uydurma liste vermek, bildiremez
olduğun "401/JSON/redirect" çöpünden daha kötüdür. Tarayıcı + Action,
kapsam içi hedeflerinde bu listeyi gerçekten üretecek durumda; ilk
adayların aggregator kökleri ve bildirim kanalları §1–2'de hazır.*
