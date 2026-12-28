# Prototipo: nuova direzione delle carte (#221)

Da buttare. Domanda: quale direzione artistica per le carte? Stesse tre carte (Comune, Rara, Leggendaria) in tre direzioni, accanto a quelle di oggi. Riferimenti dell'utente: Hearthstone e Magic, solo come ispirazione.

- **A · Scrigno**: cornice scolpita ad arco, nastro col nome, medaglie grandi.
- **B · Racconto**: scena larga, targhe ordinate, riquadro con la frase.
- **C · Manifesto**: illustrazione a tutta carta, nome in diagonale, segnalibro con le stelle.

```
INKSCAPE=<percorso di inkscape.com> sh build.sh
godot --path ../.. res://prototypes/card_direction/main.tscn -- --out=C:/tmp/carte
```

Con `--six` fa invece le sei rarità della A e stampa i tempi delle foto. Immagini in `screenshots/`.

**Esito (2026-12-28):** scelta la **A · Scrigno**, senza segnalibro e senza frase. Produzione: #224–#228.

Le frasi di Comune e Rara sono provvisorie: oggi le hanno solo Segrete e Leggendarie della prima città. Tempi misurati solo in parte: le due foto costano ~0,5 ms di scheda video e ~0,4 ms di montaggio (RX 6800 XT), senza contorno, cornice e testi.
