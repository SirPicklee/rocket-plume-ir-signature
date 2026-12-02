# Proje 3 — Plüm IR İmzası: Notlar

## Adım 2 — CEA (1 Aralık 2026)
- Motor: Merlin 1D sınıfı, LOX/RP-1, deniz seviyesi. Pc = 97 bar, O/F = 2,36, Ae/At = 16.
- Araç: NASA CEA v3 Python paketi (`pip install cea`), betik `01_cea/cea_merlin1d.py`.
- Sonuç (denge akışı): Tc = 3643 K, c* = 1812 m/s, γ_oda = 1,148, M = 22,7 g/mol;
  çıkış: Pe = 0,69 bar, Te = 1828 K, Me = 3,51, Isp_SL ≈ 306 s, Isp_vac ≈ 337 s (ideal).
- Donmuş akış (oda kompozisyonunda donmuş): Te = 1394 K, Pe = 0,59 bar, Me = 3,72.
- Çıkış mol kesirleri (denge): H2O 0,347, CO 0,316, CO2 0,190, H2 0,147 → yakıtça zengin, CO + H2 bol.
- Boyutlandırma (F_SL = 845 kN): At = 0,0526 m², Dt = 0,259 m, De = 1,036 m, ṁ ≈ 282 kg/s.
- Repo kıyası: aircraft-nozzle-interactive Dt = 0,244 m (yakın); regenerative-cooling-simulator Dt = 0,13 m (çok küçük, ~210 kN verir).
  Tc: repolar 3400 / 3518 K, CEA 3643 K (ideal adyabatik; gerçek değer kayıplarla biraz düşük).
- Pe (0,69 bar) < Pa (1,013 bar) → deniz seviyesinde aşırı genişlemiş plüm → Mach diski bekleniyor.
- Sınırlama notu: donmuş kimya plümde CO/H2'nin havayla yanmasını (afterburning) ihmal eder;
  bu, gerçek plümde sıcaklığı ve IR imzasını artırır. Raporda belirtilecek.

## Adım 3 — Nozul konturu (1 Aralık 2026)
- Kendi MoC kodu (aircraft-nozzle-interactive, `calculate_bell_nozzle`) γ = 1,20, Me = 3,60 (ε = 16), Rt = 129,5 mm ile çalıştırıldı.
  Not: koddaki çan duvarı MoC'tan türetilmiyor, önceden verilen parabol (θ_başlangıç = 30°); boğazda yuvarlatma yok (köşe).
- CFD konturu: standart Rao %80 çan (θn = 27°, θe = 9°, Huzel & Huang grafiğinden yaklaşık), boğaz yayları 1,5 Rt / 0,382 Rt,
  45° yakınsak, Ac/At = 3,7 (regen-sim preset oranı), oda silindiri 0,30 m (yalnız CFD girişi).
- Boyutlar: Dt = 259 mm, De = 1036 mm, Dc = 498 mm, ıraksak boy 1,165 m, toplam 1,691 m.
- MoC kodu ile kıyas: aynı ε ve boyda iki duvar yakın; en büyük fark 22 mm (%7) x ≈ 0,52 m civarında, çıkışta aynı (`01_nozzle_contour.png`).
- Dosyalar: `02_nozzle/nozzle_contour_m.csv` (x, r [m]), `nozzle_contour_mm.txt` (SpaceClaim için x y z [mm]).

## Adım 4 — Geometri (1 Aralık 2026)
- SpaceClaim 2025 R2 (tek başına) + betik `03_geometry/plume_domain_spaceclaim.py` → `03_geometry/plume_domain.scdocx`.
- 2D eksenel simetrik yüzey (XY düzlemi, x = eksen): x = −5 … 40 m, r = 0 … 10 m; nozul ağzı 10 mm; gövde yarıçapı 0,528 m.
- Yüzey alanı 447,2753 m² (Python ile hesaplanan beklenen değerle aynı), 9 kenar.
- Named selections: inlet, nozzle_wall (2 kenar: oda silindiri + spline), lip, body_wall, farfield_upstream, farfield_top, outlet, axis, fluid (yüzey).
- SpaceClaim API tuzakları: `SketchNurbs.CreateFrom2DPoints(False, pts)` (3. argüman yok);
  betik Interpreter'da `exec` ile çalışınca `EvalMid()` / `GetName()` yok → `e.Shape.StartPoint/EndPoint` ve `.Name` kullan;
  en güvenlisi betiği Script Editor'de ▶ Run ile çalıştırmak. `DocumentSave.Execute` `.scdocx` olarak kaydediyor.

## Adım 5 — Mesh (1 Aralık 2026)
- Workbench projesi: `PlumeIR_Project\plume.wbpj` (Fluid Flow (Fluent); Geometry → Analysis Type = 2D, sonra import).
- Ansys Meshing: CFD/Fluent, Element Size 250 mm, Growth Rate 1,1, Capture Proximity No, 2D varsayılanı Quad Dominant.
  Edge sizing: nozzle_wall 5 mm, lip 1 mm, inlet 5 mm, axis 15 mm, body_wall 30 mm.
  Inflation (nozzle_wall, lip, body_wall): First Layer 0,2 mm, 12 katman, büyüme 1,2.
- İlk deneme çöktü (global Capture Proximity = Yes + lip'te 0,5 mm alt sınır + All Quad). İkinci deneme ~3 dk'da üretildi.
- Hücre sayısı / kalite: Fluent'te Mesh → Check + Report Quality ile alınacak.
- Tuzaklar: Meshing birimi mm (status bar) — değerleri mm gir; ondalık VİRGÜL.
  Mechanical scripting: `InflationOption` ve `MethodType` atamaları çalışmadı → Inflation'lar elle düzeltildi;
  Scripting paneli (dsbrowserservice) uzaktan kontrol edilemiyor → Automation → Run Macro kullan.

## Adım 6–7 — Fluent kurulumu ve ilk koşular (1 Aralık 2026)
- Fluent (Workbench altında): 2D axisymmetric, density-based implicit, dp, 8 işlemci. Mesh ~57 bin hücre (58 354 düğüm).
  Check: alan 447,2753, min hacim > 0. Min orthogonal quality 0,096 (x = 18,7 m, r = 0,18 m), max aspect ratio 201 (gövde inflation).
- Modeller: Energy, SST k-ω, Species Transport (reaksiyonsuz, donmuş). Karışım `plume-mixture`: h2 co2 co o2 h2o n2 (n2 son, Last Species ile).
  Density ideal-gas, Cp mixing-law (türlerin Cp'si 300–5000 K piecewise-polynomial — kontrol edildi), k ve μ sabit.
- Sınırlar: inlet T0 = 3643 K, Y: h2 0,0124 / co2 0,3525 / co 0,3721 / o2 0 / h2o 0,2629 (CEA nozul çıkışı denge kompozisyonu);
  farfield_upstream pressure-inlet 0 Pa / 300 K / hava (o2 0,233); farfield_top + outlet pressure-outlet 0 Pa, backflow 300 K hava.
- Koşu 1: inlet pressure-inlet 96 bar gauge, standart init (durgun hava), 1. derece, CFL 1 → debi 3 iterasyonda ~1000 kg/s, sonra 0'a kilitlendi;
  giriş bölgesi boşaldı (100 Pa, 100 K, Mach 75), içeride 14 MPa'lık sıkışma. FMG ile yeniden başlatma da düzeltmedi.
- Koşu 2: inlet → mass-flow-inlet 282 kg/s → residual'lar 1e4–1e7'ye çıktı (ıraksama).
- Koşu 3: Solution Steering (Supersonic, FMG init) + High Speed Numerics, 500 iterasyon → patlamadı ama residual ~1'de takılı;
  nozul içi ~50–90 kPa (ortamın altında), giriş yüzeyinde ince bir vakum şeridi (100 Pa) ve Mach 26. Oda hiç basınçlanmıyor.
- Teşhis: malzeme/sınır ayarları kontrol edildi (Fluent summary + list-properties), hata görülmedi → sorun başlatma (start-up).
- Sonraki deneme planı: (1) Cell Register ile oda + yakınsak bölgesini (x < 0) seç, 97 bar / 3600 K / egzoz kompozisyonu ile PATCH et
  (şok tüpü başlangıcı); (2) inlet'i tekrar pressure-inlet'e çevir; (3) CFL 0,5–1, 1. derece ile başla, sonra steering / 2. derece.
  Alternatif: pressure-based coupled çözücü (nozul akışlarında genelde daha sağlam başlar).
- Koşu 4 (patch): inlet tekrar pressure-inlet; Cell Register `chamber` (x −0,6…0, r 0…0,3 → 2708 hücre) 96 bar gauge / 3643 K /
  egzoz kompozisyonu ile patch; 1. derece, CFL 0,5, steering kapalı, High Speed Numerics açık; 300 iterasyon.
  Sonuç: debi negatife gitti (−800 kg/s, gaz girişten DIŞARI akıyor). Boğazın hemen arkasında eksene yakın (x ≈ 0,03 m, r ≈ 0,04 m)
  tek bir bölgede basınç 2e10 Pa'ya çıkmış → yerel sayısal patlama akışı tıkıyor, oda basıncı yükselip gaz geri kaçıyor.
  Mesh o bölgede geçerli görünüyor (10–15 mm, quad ağırlıklı, birkaç üçgen).
- Ortak belirti (koşu 1–4): eksen/boğaz civarında fiziksel olmayan basınç-sıcaklık birikmesi. Ayarlar doğru → sayısal başlatma/çözücü sorunu.
- Yarın sistematik eleme: (a) pressure-based coupled (pseudo-transient) ile aynı case; (b) tutmazsa inviscid + tek tür (ideal gaz, γ=1,2)
  ile nozul testi; (c) çalışan sürüme türbülans ve türleri sırayla geri ekle. Her adımda debi 282 kg/s ve oda ~97 bar kontrolü.

## 2 Aralık 2026 — Yapılandırılmış mesh + soğuk hava testi (DÖNÜM NOKTASI)
- 2 Aralık gece denemeleri (pressure-based coupled, inviscid, patch, 3 bar ramp) eski Ansys Meshing mesh'inde hep boğaz arkasında
  eksene yakın bölgede patladı. Teşhis testi (tek tür hava, 300 K, 3 bar, inviscid) aynı mesh'te debiyi 1e4–5e5 kg/s verdi
  (teori 37 kg/s) → sorun mesh/geometride, ayarlarda değil. (İlk gün bu test yapılmalıydı — ders.)
- Ansys Meshing blok mesh'te 2 kez çöktü → mesh Python'da üretildi: `04_mesh/block_mesh.py` (seviye: coarse/medium/fine).
  4 blok (nozul içi, plüm çekirdeği, gövde üstü, plüm üstü), tamamen dörtgen, Fluent ASCII .msh.
  medium: 76 100 hücre, alan 447,2753 m², min açı kalitesi 0,29 (45° yakınsak), duvar ilk hücre 3,2 mm, eksen 17 mm.
  Yüz yönelimi: Fluent kuralı → c0 a→b yönünün SOLUNDA (ilk deneme ters yazıldı, /mesh/check yakaladı).
- Fluent tek başına (Workbench dışında), 2D dp 8 işlemci, çalışma klasörü `05_fluent_test`.
  /mesh/check temiz; axisymmetric hacim 14 132 m³ (elle hesapla aynı).
- Soğuk hava testi: pressure-based coupled, inviscid, hava ideal gaz, inlet 2 bar gauge / 300 K, diğerleri 0 Pa / 300 K.
  196 iterasyonda yakınsadı. Giriş debisi 36,77 kg/s, izentropik tıkanık debi 37,0 kg/s → %0,6 fark (Cd ≈ 0,994) ✓
  Kayıt: `05_fluent_test/cold_air_test.cas.h5 / .dat.h5`.
- Sonraki: aynı mesh üzerinde adım adım geri ekle → (1) 97 bar sıcak gaz (tek tür, γ ayarlı), (2) türler, (3) SST.

## 2 Aralık 2026 — Sıcak gaz 97 bar (tek tür)
- Tek eşdeğer gaz (MW 23,76, Cp 2099,6, γ = 1,2), inviscid, pressure-based coupled; basınç rampası 11 → 41 → 97 bar, T0 1500 → 3000 → 3643 K.
  97 bar debi 291,93 kg/s; her kademede izentropik debiden < %0,6 fark. Kayıt: `hot_gas_97bar.cas.h5/.dat.h5`, şekil `04_mach_hotgas_97bar.png`.

## 2 Aralık 2026 — Çok türlü egzoz + hava, SST, 2. derece (AKIŞ ÇÖZÜMÜ TAMAM)
- Türler (mixture-template): h2o o2 h2 co co2 n2 (n2 son), ideal-gas, Cp mixing-law, donmuş kimya.
  Inlet Y: h2o 0,2629 / o2 0 / h2 0,0124 / co 0,3721 / co2 0,3525; dış sınırlar hava (o2 0,233).
- SORUN: türler açılınca 1. iterasyonda FPE ("Divergence detected in AMG solver: species-N"), bileşim homojen başlatılsa bile.
  Sebep: inviscid → tür denkleminde difüzyon yok + durgun başlangıç (u = 0) → tür matrisi boş/tekil.
  ÇÖZÜM: Viscous → Laminar (μ, k, D sabit varsayılan) + başlangıç x-hızı 50 m/s + taze başlatmada 1. derece şemalar.
  (Ek: species AMG stabilizasyonu BCGSTAB.) Ders: inviscid + species transport birlikte kullanılmaz.
- Rampa (laminar, 1. derece): 11 bar/1500 K → 54,02 kg/s; 41 bar/3000 K → 139,43 kg/s; 97 bar/3643 K → 298,83 kg/s.
  Kayıt: `species_97bar_lam`.
- SST k-ω (+ Compressibility Effects, Production Limiter), inlet 5 % / Dh 0,498 m, farfield_upstream 1 % / 1, çıkışlar backflow 5 % / 10.
  1. derece → 298,43 kg/s (`species_97bar_sst_1st`).
- 2. derece (tüm denklemler), yakınsama ölçütü continuity 1e-5 / diğerleri 1e-6; 1000 iterasyon (toplam 2132):
  continuity 3,8e-5, diğerleri ~1e-8. Debi **291,60 kg/s** (CEA 282 → +%3,4, donmuş kimya etkisi). Kayıt: `species_97bar_sst_2nd`.
- Plume: şok elmasları aşağı akışta sönümleniyor, karışma katmanı kalınlaşıyor; nozul çıkışı ~1700–1800 K (CEA 1828 K),
  aşağı akışta çekirdek ~2200 K. 40 m çıkışta eksende süpersonik çekirdek hâlâ var (domain uzunluğu mesh çalışmasında değerlendirilecek).
  Şekiller: `figures/05_mach_sst.png`, `figures/06_temperature_sst.png`.
- Sınırlamalar: donmuş kimya → afterburning (CO/H2 + hava) yok; μ, k, D sabit (SST'de türbülans difüzyonu baskın).
- Sonraki: mesh bağımsızlığı (coarse / medium / fine, `block_mesh.py`), GCI; sonra IR (HITEMP).

## 2 Aralık 2026 — Mesh bağımsızlığı (coarse / medium / fine)
- Aynı case, Replace Mesh ile (ayarlar + medium çözümü interpolasyonla taşındı); 2. derece SST, continuity ≤ 4e-5.
  coarse 19 150 / medium 76 100 / fine 304 400 hücre (yön başına oran r = 2).
- Kayıtlar: `species_97bar_sst_2nd_coarse`, `species_97bar_sst_2nd` (medium), `species_97bar_sst_2nd_fine`;
  profiller `profiles_{coarse,medium,fine}.csv` (eksen + x = 2/5/10/20 m radyal hatlar; T, Mach, u, p, k, H2O/CO2/CO/O2 mol kesri).
- Debi: 291,69 / 291,60 / 291,71 kg/s (fark < %0,04).
- Medium–fine farkı: eksen T (x=10 m) %0,07, Tmax (x=10 m) %0,27, plume yarıçapı (H2O %10, x=10 m) %0,27;
  x = 20 m'de %0,5–0,7 (salınımlı yakınsama). GCI_fine tüm büyüklüklerde < %1.
  Tablo: `05_fluent_test/mesh_independence_gci.csv`; şekil `figures/07_mesh_independence.png`.
- Karar: IR hesabı için **medium** mesh yeterli (fine ile fark < %1); fine sonucu referans olarak saklandı.
- Not: okuma sırasında "turbulent viscosity limited to viscosity ratio 1e5 in 8107 cells" uyarısı (dış, durgun hava bölgesi) — plume'u etkilemiyor, takip edilecek.

## 2 Aralık 2026 — IR (MWIR) ilk sonuç: RADCAL bant modeli
- Fluent medium çözümünden tam alan: `05_fluent_test/field_medium.csv` (76 100 hücre; T, mutlak p, H2O/CO2/CO mol kesri, Mach, u, hücre hacmi; 2π·ΣV = 14 132 m³ ✓).
- hitran.org bulut ortamından erişilemedi (proxy 403) → HITEMP yerine FDS'in açık kaynaklı RADCAL dar-bant modeli (firemodels/fds `Source/rcal.f90`)
  gfortran ile derlendi, C arayüzlü LOS sarmalayıcı (Curtis-Godson). Doğrulama: 1000 K, 1 m, x_CO2 0,1 → ε = 0,112 (Leckner ~0,11) ✓.
- Işın izleme: yandan paralel görüş, 10 cm × 2,5 cm piksel (388 × 120 × 2), ışın adımı 2 cm, 2020–3320 cm⁻¹ / 25 cm⁻¹ (53 kanal),
  nozul içi ve donanım dahil değil, soğuk arka plan. Süre 21 dk (2 çekirdek).
- Sonuç (atmosfer öncesi): yandan ışıma şiddeti 3–5 µm **419 kW/sr**; 4,5–5 µm 136, 4,3 µm CO2 bandı 48, 3–4,1 µm 216 kW/sr.
  Spektrumda CO2 4,3 µm merkezinde öz-soğurma (plume'un soğuk dış katmanı), mavi tepe ~4,18 µm, en yüksek ~4,66 µm (CO + CO2 kırmızı kanat).
- Atmosfer: deniz seviyesi yatay yol, 288 K, 420 ppm CO2, %50 RH (RADCAL) + aerosol (Kim modeli, görüş 23 km).
  Bant geçirgenliği 1 / 10 / 100 km: 0,71 / 0,32 / 0,02.
- Sensör (varsayım): NEI = NETD·dL/dT·IFOV² → soğutmalı MWIR kamera (20 mK, 0,25 mrad) 8e-11 W/m²; IRST (15 mK, 0,05 mrad) 2,4e-12 W/m².
  SNR 5, nokta hedef, arka plan kargaşası yok → menzil 379 km / 556 km. Ufuk sınırı (gözlemci 10 m): plume 1 km irtifada 124 km, 10 km'de 368 km
  → açık havada tespit sinyalle değil **ufukla** sınırlı.
- Şekiller: `figures/08_mwir_image_spectrum_radcal.png`, `figures/09_detection_range_radcal.png`.
- Sınırlamalar: bant modeli (25 cm⁻¹) + bant-ortalamalı atmosfer çarpımı (sıcak/soğuk çizgi korelasyonu yok → 4,3 µm civarı belirsiz),
  RADCAL ~2500 K üstünde ekstrapolasyon, donmuş kimya (afterburning yok), nozul/gövde ve güneş/gökyüzü arka planı yok.
- Sonraki: HITEMP (kullanıcı HITRAN hesabıyla indirir) ile aynı zincir + karşılaştırma; sonra GitHub/README/LinkedIn.
