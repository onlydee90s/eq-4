# EQ-4 — pełny opis wtyczki

**EQ-4** to prosty, czytelny 4-pasmowy equalizer parametryczny na MPC
One/One+ w trybie standalone, w komiksowej szacie MAG (ciemny slate panel,
halftone, żółto-pomarańczowe logo EQ-4, płomienie i eksplozja w rogach,
chunky pokrętła z pomarańczowymi wskazówkami, bez pomarańczowych podziałek
wokół pokręteł). Producent: **Underdog**, wersja **1.1.8**, uid `DEQ4`.

W wersji **1.1.7** naprawione Q-Linki działające od tyłu na MPC One+ (zgłoszenie użytkownika): bank 1 = LOW, bank 2 = MID 1, bank 3 = MID 2, bank 4 = HIGH, w każdym Gain/Freq/Q/On/Off. Siatka Q-Link jest numerowana od dołu (górny wiersz Q13–Q16), a przy `RowTopDown` bank 1 to Q13–Q16 — wcześniej LOW siedziało w Q1–Q4, więc pierwszy bank sterował HIGH. Program Mode Q1.. od LOW. DSP, parametry, presety i uid bez zmian.

W wersji **1.1.5** naprawiona synchronizacja presetów z ekranem MPC: wybór presetu u góry wtyczki (pasek hosta) od razu aktualizuje wszystkie pokrętła na ekranie — wcześniej dźwięk się zmieniał, ale ekran pokazywał wartości poprzedniego presetu, dopóki nie dotknęło się bannera presetu w samej wtyczce. Poprawki zapisane w projekcie (tweaki) nadal nie są nadpisywane fabrycznym presetem przy wczytaniu. DSP, parametry, presety, skin, Q-Linki i uid bez zmian.

W wersji **1.1.4** naprawione ładowanie na MPC One+: wersja 1.1.3 nie montowała się w insercie (MPC wychodził z wyboru wtyczki bez błędu). Przywrócone wartości z ostatniej działającej paczki 1.1.2: niepusty prostokąt grupy Q-Link (`qlinkBoundsData`), `Bank Direction: RowTopDown` i grubość obrysu Focus 1.0. Ramki wokół pokręteł nadal zdjęte (Focus przezroczysty, widoczny tylko przy fokusie), mapowania Q-Link, układ, DSP, parametry, presety i uid bez zmian.

W wersji **1.1.3** zdjęto pomarańczowe prostokątne ramki wokół
pokręteł i przycisków, które MPC rysowało na sprzęcie (widoczne na
zdjęciach z MPC One+ z 2026-12-23): komponent Focus skina jest teraz
przezroczysty i widoczny tylko przy fokusie, a podświetlenie
grupy Q-Link (większa pomarańczowa ramka z ikoną Q) wyłączone
(`qlinkBoundsData: []`) — Q-Linki działają dalej, znika tylko
ramka. DSP, parametry, presety
i uid `DEQ4` bez zmian.

W wersji **1.1.2** producent zmieniony z **Dee** na **Underdog**
(folder `Underdog - VST - EQ-4`, w menu External Plugins → Underdog → EQ-4);
DSP, parametry, presety i uid `DEQ4` bez zmian. Stary folder
`Dee - VST - EQ-4` należy usunąć z `VST2 Plugins`, żeby MPC nie
widziało dwóch kopii wtyczki.

## Jak to działa

Cztery pasma minimum-phase (biquady RBJ), zero latencji, niskie CPU:

1. **LOW** — Low-Shelf (czerwony pasek).
2. **MID 1** — Bell (żółty).
3. **MID 2** — Bell (turkusowy).
4. **HIGH** — High-Shelf (magenta).

Każde pasmo: **ON/OFF**, **FREQ** 20 Hz–20 kHz, **GAIN** ±15 dB,
**Q** 0,1–18. Przed pasmami filtr **HPF** 24 dB/okt (20–1000 Hz, ON/OFF),
na końcu **OUTPUT** ±24 dB i globalny **BYPASS** (pomarańczowy przycisk
u góry po prawej; bypass jest w pełni transparentny).

## Jedna strona, same pokrętła

Wszystko jest na **jednej stronie** — bez wykresu i bez przeciągania
węzła (v1.1.0 na życzenie: „z samymi pokrętłami”, „wszystko na jednej
stronie”, „byleby nie zachodziło na siebie”):

- Cztery wiersze pasm **LOW / MID 1 / MID 2 / HIGH** (każdy w swoim
  kolorze), a w każdym pokrętła **GAIN / FREQ / Q** z wartościami
  i przycisk **ON/OFF**.
- Prawa kolumna: pokrętło **HPF**, przycisk **HPF ON/OFF** i pokrętło
  **OUTPUT**.
- U góry ramka wyboru presetu i pomarańczowy **BYPASS**.

## Q-Linki (banki po 4 na pasmo)

Na MPC One+ (4 pokrętła, przycisk Q-LINK przełącza banki):
- **Bank 1** LOW: Gain, Freq, Q, On/Off
- **Bank 2** MID 1: Gain, Freq, Q, On/Off
- **Bank 3** MID 2: Gain, Freq, Q, On/Off
- **Bank 4** HIGH: Gain, Freq, Q, On/Off

(Screen Mode w pliku Q-Links.json to wiersze Q13–Q16 / Q9–Q12 /
Q5–Q8 / Q1–Q4, bo siatka jest numerowana od dołu; Program Mode
Q1–Q16 w kolejności LOW → HIGH.)

Dotknięcie kontrolki na ekranie też przełącza bank Q-Linków.

## Presety (6)

Wybór w komiksowej ramce u góry ekranu (dotknij / dwuklik = lista)
albo jako programy wtyczki w MPC. Wybór presetu ustawia pokrętła.

| Preset | HPF | Low | Mid 1 | Mid 2 | High | Out |
|---|---|---|---|---|---|---|
| Flat | 30 Hz | 100 Hz / 0 dB | 500 / 0 | 2,5k / 0 | 8k / 0 | 0 |
| Vocal | 90 Hz | 120 / −2 | 350 / −2,5 | 3,2k / +3 | 10k / +2,5 | 0 |
| Drum Bus | 35 Hz | 90 / +4 | 400 / −2 | 3k / +2,5 | 9k / +3 | −2 |
| Bass Clean | 45 Hz | 80 / +2 | 250 / −3 | 2k / 0 | 8k / 0 | 0 |
| Air | 30 Hz | 100 / 0 | 500 / −1 | 4k / +1,5 | 12k / +4 | −1 |
| Comic POW | 40 Hz | 85 / +4,5 | 300 / +3 | 2,5k / −2 | 9k / +4 | −3 |

## Instalacja

Wymagania: MPC OS **3.10.1+**, włączone **Enable Enhancements**
i **External Plugin Support** (Preferences → Enhancements (Beta)).
Zrób kopię zapasową projektów przed instalacją wtyczek zewnętrznych.

1. Rozpakuj zip.
2. Usuń stary folder `Dee - VST - EQ-4` z `VST2 Plugins` (jeśli jest),
   a następnie skopiuj folder `Underdog - VST - EQ-4` do folderu `VST2 Plugins`
   w głównym katalogu pendrive'a / karty SD (utwórz go, jeśli nie ma).
3. Włóż nośnik do MPC i zrestartuj urządzenie.
4. Dodaj na ścieżkę: Insert FX → External Plugins → Underdog → EQ-4.
5. Po aktualizacji wtyczki usuń ją ze ścieżki i dodaj ponownie
   (albo restart MPC), inaczej MPC może trzymać starą wersję.

## Ograniczenia v1.1.8

- Brak wykresu krzywej EQ i analizatora (skin SDK nie rysuje żywej
  krzywej; od v1.1.0 interfejs to same pokrętła na jednej stronie).
- Brak oversamplingu i trybu M/S — celowo: zero latencji, niskie CPU.

Bank 1 = LOW, dalej MID 1, MID 2, HIGH. HPF i OUTPUT nie mają slotu Q-Link (16 slotów zajmują pasma) — tylko dotyk.

## Wersje PC (od 1.1.8)

W wersji **1.1.8** doszły wersje PC — ten sam uid `DEQ4`, DSP,
parametry, presety i Q-Linki co standalone, projekty działają dalej:

1. **MPC Software (Windows)** — paczka `eq-4-1.1.8-mpc-software-windows.zip`
   z folderem `Underdog - VST - EQ-4` zawierającym bibliotekę Windows
   oraz desktopowe skiny `Plugin Skins/GUI-Popout.json` i `GUI.json`
   (bez nich MPC Software pokazuje generyczne suwaki zamiast skina MAG —
   lekcja z EQ-8 1.4.2/1.4.3). Okno: układ jak na standalone: preset w bannerze u góry, BYPASS, cztery wiersze pasm (Gain/Freq/Q + ON/OFF), po prawej HPF, HPF ON/OFF i OUTPUT; preset wybiera się
   z listy w komiksowym bannerze u góry (jak okienko presetów w MAG),
   kontrolki stoją wprost na panelu, bez ramek i przyciemnień.
   Instalacja: zamknij MPC 3, usuń starą kopię folderu z
   `Dokumenty\MPC 3\VST2 Plugins` (sprawdź też
   `C:\ProgramData\Akai\MPC 3\VST2 Plugins`), skopiuj cały folder
   `Underdog - VST - EQ-4`, zrób Tools > Rescan 'External' Plugins
   i dodaj wtyczkę na ścieżkę od nowa. Wymagane MPC Software 3.10.2+.
   Ten sam folder działa też na standalone MPC. Szczegóły:
   `INSTALACJA-MPC-SOFTWARE.txt` w paczce.
2. **VST3 (Windows x64, do Abletona)** — paczka
   `eq-4-1.1.8-vst3-windows.zip`, producent Underdog, nazwa
   EQ-4. Edytor 1280×628 w układzie standalone na tej samej grafice
   panelu; pokrętła: przeciąganie w pionie (Shift = precyzyjnie), kółko
   myszy, dwuklik = wartość domyślna; preset: klik w banner z nazwą
   (lewa część = poprzedni, reszta = następny, prawy klik = poprzedni,
   kółko myszy nad bannerem); zmiana presetu powiadamia hosta o
   programie i każdym zmienionym parametrze. Instalacja: zamknij
   Abletona, usuń stary folder `EQ-4.vst3` z
   `C:\Program Files\Common Files\VST3`, skopiuj nowy, Alt+Rescan
   w Preferences → Plug-Ins; wtyczka: Plug-Ins → VST3 → Underdog →
   EQ-4. Szczegóły: `INSTALACJA-VST3.txt` w paczce.

Ograniczenie, uczciwie: wersje PC zweryfikowano buildem (0 błędów /
0 ostrzeżeń), walidatorem strict, podglądem UI i symulatorem hosta SDK
(MPC Software) oraz buildem PE32+ x86-64, testem DSP offline i raw-ABI
host simem (VST3), ale **nie testowano ich jeszcze na prawdziwym
Windows / MPC Software / Abletonie**. Biblioteki Windows są
niepodpisane.
