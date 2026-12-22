# Design Systems Dataset v33: AI kodiranje, prvo merenje (T1), stanje 13. 12. 2026.

Dva AI kodera (ChatGPT/Codex gpt-6.2-sol i Qwen3.6:35b, Ollama, temperatura 0, seed 42, think=false); treći "koder" je skripta (referentne vrednosti, nisu gold standard). Skup: 55 snimaka početnih stranica; protokol (kodbuk v0.3) zaključan 13. 12. 2026. Nema ljudskih kodera u ovom merenju; ovo nije dokaz pouzdanosti kodbuka.

## Tok
- Pilot v0.1: Qwen je davao "nejasno" za neprazne snimke; protokol je menjan u v0.2, pa v0.3 (V3 broji samo reči documentation, docs, getting started i njihove prevode; naziv vodiča nije dokumentacija).
- Validacija pod v0.3 (27 jedinica), kapa ChatGPT–Qwen: V1 0,91, V2 0,65, V3 0,40, V4 1,0, V5 1,0, V6 1,0, V7 0,91, V8 0,90, V9 0,83, V10 0,89. V2 i V3 su ispod praga 0,70; odlučeno je da se kodbuk ne podešava dalje na istih 55 snimaka, nego da se V2 i V3 prijave kao ispod praga.

## T1 (svih 55 snimaka; 53 do 54 uporedivih), kapa ChatGPT–Qwen
V1 0,876 (CI 0,71–1,0), V2 0,779 (0,22–1,0; mali broj odgovora "ne"), V3 0,419 (0,16–0,66; ispod praga), V4 0,950, V5 1,000, V6 0,923, V7 0,950, V8 0,822, V9 0,867, V10 0,930.

## Napomene
- ChatGPT–Skript je nizak za V2, V3, V5, V8, V9 i V10 (kapa 0,23–0,67): skript koristi ključne reči i drugi datum snimka. Prijavljuje se kao neslaganje skripte, ne kao greška kodbuka.
- Dokaz: ChatGPT 261 doslovno i 289 "nema"; Qwen 212 doslovno, 44 nedoslovno i 293 "nema". "Nema" je legitimno kad je vrednost "ne"; kontrolna skripta to još ne razdvaja.
