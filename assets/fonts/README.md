# Caratteri

Tutti a licenza libera SIL OFL 1.1: si possono includere nel gioco e venderlo, purché il file
della licenza resti accanto al carattere (`OFL.txt` in ogni cartella).

| File | Carattere | Da dove | Per cosa |
|---|---|---|---|
| `courier_prime/` | Courier Prime Regular | [Google Fonts](https://github.com/google/fonts/tree/main/ofl/courierprime) | lo scontrino del resoconto serale (SPEC §5.5, §10) |
| `patrick_hand/` | Patrick Hand Regular | [Google Fonts](https://github.com/google/fonts/tree/main/ofl/patrickhand) | tutta l'interfaccia scritta a mano (`Cartoleria`) e lo stile Schizzo |
| `barlow/` | Barlow Bold | [Google Fonts](https://github.com/google/fonts/tree/main/ofl/barlow) | le scritte sulle carte |
| `erica_one/` | Erica One Regular | [Google Fonts](https://github.com/google/fonts/tree/main/ofl/ericaone) | il nome sulle carte |
| `comic_neue/` | Comic Neue Bold | [Google Fonts](https://github.com/google/fonts/tree/main/ofl/comicneue) | le bustine a fumetto |
| `pixelify_sans/` | Pixelify Sans | [Google Fonts](https://github.com/google/fonts/tree/main/ofl/pixelifysans) | le bustine Pixel |
| `gelasio/` | Gelasio | [Google Fonts](https://github.com/google/fonts/tree/main/ofl/gelasio) | le bustine da museo |
| `noto_symbols2/` | Noto Sans Symbols 2 Regular | [Google Fonts](https://github.com/google/fonts/tree/main/ofl/notosanssymbols2) | riserva per i simboli che gli altri non hanno: ★ ▲ ▼ ✦ ✗ ✓ |

I file `.tres` sono i caratteri da usare nel gioco: ognuno è un carattere della tabella con Noto
Sans Symbols 2 come riserva (`receipt`, `hand`, `card`, `card_name`, `pack_comic`, `pack_pixel`, `pack_museum`).
`test/localization_test.gd` controlla che ognuno abbia tutte le lettere delle sei lingue, tranne `card_name`: i nomi delle
carte sono inventati e uguali in tutte le lingue.
