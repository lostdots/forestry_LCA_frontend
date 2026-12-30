# Forestry LCA GUI

## Start

```powershell
python -m pip install -r requirements.txt
python -m streamlit run gui_app.py
```

Die GUI verwendet `helper_functions.py`, `machines.py`, `pathways.py` und die vier
CSV-Eingabedateien im Projektverzeichnis. Eine Sitzung beginnt mit temporären
Kopien der CSV-Dateien. Die Seiten bieten Szenarioberechnung, Pathway Creator,
Sensitivitätsanalyse und Editoren für Use Cases, Maschinen und Emissionsfaktoren.

Die Schaltfläche **Ins Original übernehmen** und entsprechende Speicheraktionen
ändern Dateien im Projektverzeichnis (`pathways.py` oder CSV-Eingaben). Die
Download-Schaltflächen exportieren die bearbeiteten Daten als CSV.

Die Bilder des Pathway Creators liegen neben `gui_app.py` im Repository-Root:
`Bild_Axt_am_Stock.png`, `Bild_Forwarding.png` und `Bild_LKW.png`.
