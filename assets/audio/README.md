# File audio

Come si aggiunge un suono (SPEC §10.3). `test/audio/audio_files_test.gd` controlla le regole segnate con ✔.

1. Metti il file nella cartella giusta. ✔ Fuori da queste cartelle non va niente.

| Cartella | Cosa | Formato | Canali | Loop |
|---|---|---|---|---|
| `world/` | suoni in 3D, che arrivano da un punto | WAV 16 bit | **mono** | solo se il nome finisce in `_loop` |
| `voices/` | voci e borbottio | WAV 16 bit | **mono** | no |
| `flat/` | interfaccia, banco da lavoro, quello che hai addosso | WAV 16 bit | mono o stereo | solo se il nome finisce in `_loop` |
| `music/` | brani e radio | OGG Vorbis | stereo | sempre |

2. **Nel pannello Importa di Godot** ✔: per il mono, *Force > Mono*; per il loop, *Edit > Loop Mode: Forward* (WAV) o *Loop* (OGG). Un suono stereo in 3D perde la direzione.
3. **Volume uniforme:** picco tra −12 e −0,5 dBFS nei WAV ✔ (`edit/normalize` resta spento, altrimenti un fruscio diventa forte come un allarme); musica a circa −20 LUFS, uguale per tutti i brani. Quanto si sente un suono nel gioco si decide con `db` in `SoundBook`, non rifacendo il file.
4. **Nessun clic:** un loop finisce dove comincia; un suono breve parte e finisce a zero.
5. **Riprese diverse:** `<nome>_1.wav`, `<nome>_2.wav`… In `SoundBook` la riga dà un array e ogni volta ne esce una. I suoni dell'interfaccia (`ui_*`, `receipt_*`) li suona `Audio.paper` (`PaperSounds`), e i pulsanti sono già collegati.
6. **Rumori di fondo:** 24 kHz bastano, e un loop lungo pesa la metà. Quelli di un posto li accende `PlaceAmbience`, quelli dei macchinari `MachineSounds`.
7. **La riga in `scripts/audio/sound_book.gd`:** che posto ha nel mix, quanto fa abbassare il resto, quante copie, quanto varia. Si suona con `Audio.speaker` o `Audio.flat` e `Audio.play`, mai con `play()`.
8. **Un brano:** il file in `music/` e la sua riga in `data/music.tres`, che dice quale brano ha ogni posto. ✔ Niente da toccare nel codice.
9. **La licenza** in `docs/licenze.md`, nello stesso commit. Il file di licenza originale resta in `assets/audio/licenses/<pacchetto>/`.
