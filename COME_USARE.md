# Come si usa (in breve)

Questo strumento controlla se un servizio QNX "fa capire" il suo segreto dal tempo di risposta.
In QNX ogni servizio è un processo separato: un altro programma sullo stesso computer di bordo
può misurare quanto ci mette a rispondere. Se ci mette tempi diversi a seconda del segreto
(una chiave, un PIN, una firma), quel segreto si può ricostruire. Quasi nessuno lo controlla.

## Provarlo subito, senza QNX
    python -m leak sim --mode leaky  --recover
Trova la falla e ricostruisce la chiave di prova dai soli tempi.

    python -m leak sim --mode fixed
Versione a tempo costante: nessuna falla rilevata nel test.

I report finiscono nella cartella `workspace/` (report.md in parole semplici, report.json per i tool).

## Su una vera scheda QNX 8.0
1. Compili i due programmi C in `target/` con `qcc -Vgcc_ntox86_64`.
2. Sulla scheda avvii il servizio di prova e poi il "probe", che scrive un file CSV.
3. Sul PC: sposti il CSV in `workspace/` e lanci `python -m leak analyze --csv out.csv`.

La ricostruzione della chiave funziona nel simulatore. Su QEMU non è riuscita con 101–301 campioni per tentativo: su hardware servono più campioni o una statistica più robusta. La funzione verificata è il rilevamento della falla.

## Regole
Niente rete, niente porte aperte, solo libreria standard. Tutti i file restano in `workspace/`.
Prima di condividere qualcosa: `python scripts/check_before_publish.py`.
