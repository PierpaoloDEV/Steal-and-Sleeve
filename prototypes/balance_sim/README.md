# Simulatore di bilanciamento (usa e getta)

Gioca la prima città giorno per giorno con le formule di `SPEC.md` e un giocatore che compra ciò che si ripaga prima.
Risponde al ticket [Verificare il bilanciamento fino alla villa con un simulatore](https://github.com/PierpaoloDEV/Steal-and-Sleeve/issues/17). Da non unire a `main`.

    uv run --python 3.12 proposal.py spec         # lo spec com'era
    uv run --python 3.12 proposal.py v60          # le correzioni decise (v100: con la villa a 100 M)
    uv run --python 3.12 proposal.py bravo        # anche: scarso, corsa, normale, completo
    uv run --python 3.12 proposal.py shelf10000   # chi compra, con Tutto lo scaffale a 10.000 €
    uv run --python 3.12 proposal.py roi          # in quanti giorni si ripaga ogni potenziamento
    uv run --python 3.12 layout.py                # ci stanno i nastri nel retrobottega?

- `sim.py`: modello e listino dello spec; `proposal.py`: correzioni e prove.
- Ogni prova dura da 1 a 8 minuti.
- **Stime, non misure:** distanze della strada, tempo perso a guardarsi intorno, quota di tempo in cui si può aspirare (solo il livello 3 viene da un prototipo), quota di spazio usabile nei retrobottega 5 e 6.
- **Non simulati:** Radar, Occhiali, Palo, Hacker, Compratore, Scontrino falso, Inchiostro olografico, Secondo veicolo.
