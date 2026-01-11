Ich möchte ein lokales semantisches Suchsystem für PDFs und Plaintext Dateien wie markdown, csv, epub, ... entwickeln, das auf meinem MacBook läuft. Das System soll mir helfen, Papers, Artikel, Zeitschriften und eigene Notizen zu durchsuchen und neue Verbindungen zwischen Dokumenten zu entdecken.

## Projektziele

1. **Lokale semantische Suche** über PDF- und Markdown-Dateien
2. **Vollständig offline** - keine Cloud-Services
3. **Effizient auf MacBook M1/M2** - optimiert für Apple Silicon
4. **Entdeckung von Verbindungen** zwischen Dokumenten durch Ähnlichkeitssuche
5. **Einfache Bedienung** über eine Web-Oberfläche

## Technische Anforderungen

### Stack-Präferenzen

- **Backend**: Python (für ML/Embedding-Libraries)
- **Embedding-Modell**: Deutsch+Englisch Support
- **Vektordatenbank**: ChromaDB (einfache Integration, persistente Speicherung)
- **PDF-Verarbeitung**: PyMuPDF (pymupdf) oder pdfplumber
- **Markdown-Verarbeitung**: Python-Markdown oder direkt einlesen
- **UI**: React + ShadCn
- **Optional**: FAISS für Performance-kritische Suchen

### Funktionale Anforderungen

1. **Dokumenten-Indexierung**

   - Automatisches Scannen eines konfigurierbaren Ordners
   - Extraktion von Text aus PDFs (mit Fehlerbehandlung für komplexe PDFs)
   - Einlesen von Markdown-Dateien
   - Intelligentes Chunking (500-1000 Tokens pro Chunk, mit Overlap)
   - Metadaten-Speicherung (Dateiname, Pfad, Erstellungsdatum, Dokumenttyp)
   - Inkrementelles Update (nur neue/geänderte Dateien neu indexieren)

2. **Embedding-Generierung**

   - Batch-Verarbeitung für Effizienz
   - Progress-Anzeige während Indexierung
   - Caching von Embeddings
   - Optimierung für M1/M2 (MPS wenn möglich)

3. **Such-Funktionalität**

   - Semantische Suche über Query
   - Top-K ähnlichste Dokumente/Chunks
   - Relevanz-Score anzeigen
   - Optional: Hybrid Search (semantisch + BM25 Keyword-Suche kombiniert)
   - Filter nach Dokumenttyp, Datum, etc.

4. **Visualisierung & Discovery**

   - Anzeige der Suchergebnisse mit Kontext (Chunk + umgebender Text)
   - Link zum Originaldokument
   - "Ähnliche Dokumente" für jedes Ergebnis
   - Optional: 2D-Projektion der Embeddings (UMAP/t-SNE) zur Cluster-Visualisierung
   - Optional: Graph-Ansicht der Dokument-Beziehungen

5. **Benutzeroberfläche**
   - Einfaches Such-Interface
   - Indexierungs-Status und Statistiken
   - Konfiguration (Ordner-Pfad, Anzahl Ergebnisse, etc.)
   - Export von Ergebnissen

## Implementierungsplan - Was ich von dir brauche

Bitte erstelle einen **detaillierten Implementierungsplan** mit folgenden Elementen:

### 1. Projektstruktur

- Empfohlene Ordnerstruktur für das Projekt
- Welche Module/Dateien für welche Funktionen
- Wie Konfiguration gehandhabt werden soll

### 2. Architektur-Übersicht

- Datenfluss von PDF/MD → Embedding → Datenbank → Suche
- Welche Komponenten miteinander interagieren
- Wichtige Design-Entscheidungen und deren Begründung

### 3. Implementierungs-Schritte

Bitte unterteile die Implementierung in logische Phasen:

**Phase 1: Basis-Setup & PDF-Verarbeitung**

- Projekt-Setup (venv, dependencies)
- PDF-Text-Extraktion implementieren
- Markdown-Einlesen implementieren
- Basis-Chunking-Strategie

**Phase 2: Embedding & Indexierung**

- Sentence-Transformers Integration
- ChromaDB Setup und Konfiguration
- Batch-Embedding-Pipeline
- Metadaten-Schema definieren

**Phase 3: Such-Funktionalität**

- Basis semantische Suche
- Ranking und Scoring
- Kontext-Retrieval (umgebende Chunks)

**Phase 4: UI & Integration**

- Streamlit/Gradio Interface
- Indexierungs-Workflow
- Such-Interface
- Ergebnis-Anzeige

**Phase 5: Optimierungen & Features**

- Inkrementelle Updates
- Hybrid Search (optional)
- Visualisierungen (optional)
- Performance-Tuning

### 4. Konkrete Code-Beispiele

Bitte liefere **funktionierenden Starter-Code** für:

- Setup-Script (`setup.py` oder `pyproject.toml`)
- Kern-Module (mindestens Stubs mit Docstrings)
- Konfigurationsdatei-Template
- Beispiel-Usage-Code

### 5. Technische Herausforderungen

Identifiziere potenzielle Probleme und schlage Lösungen vor:

- Umgang mit großen PDF-Dateien
- Chunking-Strategie (wie verhindere ich, dass semantisch zusammenhängende Abschnitte getrennt werden?)
- Performance bei wachsender Dokumentenzahl
- Speicherverwaltung auf MacBook
- Umgang mit mehrsprachigen Dokumenten (Deutsch + Englisch gemischt)

### 6. Testing-Strategie

- Wie kann ich die Qualität der Embeddings testen?
- Wie evaluiere ich die Such-Relevanz?
- Test-Daten-Vorschläge

### 7. Deployment & Nutzung

- Installation-Guide
- Wie starte ich das System?
- Wie füge ich neue Dokumente hinzu?
- Backup-Strategie für die Vektordatenbank

## Zusätzliche Überlegungen

### Performance-Ziele

- Indexierung: ~100 PDF-Seiten pro Minute (grober Richtwert)
- Suche: <1 Sekunde für Ergebnisse bei bis zu 10.000 Chunks
- Speicher: Sollte mit 16GB RAM gut funktionieren

### Daten-Beispiel

Meine typischen Dokumente:

- Wissenschaftliche Papers (PDF, 10-30 Seiten, oft deutsch + englisch gemischt)
- Markdown-Notizen (persönliche Zusammenfassungen, 1-10 Seiten)
- Artikel/Blogposts (PDF-Export, variabel)
- Ebooks
- Geschätzte Gesamtgröße: 500-1000 Dokumente initial, wachsend

### Nice-to-Have Features (Zukunft)

- Automatische Tagging basierend auf Inhalt
- Zeitliche Entwicklung von Themen tracken
- OCR-Support für gescannte PDFs
- Zitationsgraph zwischen Papers erkennen

## Erwartete Ausgabe

Ich erwarte von dir:

1. ✅ **Einen klaren, phasenweisen Implementierungsplan**
2. ✅ **Projekt-Setup mit allen notwendigen Dependencies**
3. ✅ **Architektur-Diagramm oder detaillierte Beschreibung**
4. ✅ **Starter-Code für alle Kern-Komponenten**
5. ✅ **Konkrete nächste Schritte zum Loslegen**
6. ✅ **Best Practices und Pitfalls, die ich vermeiden sollte**

## Zusatzfragen

Bitte beantworte auch:

1. **Chunking-Strategie**: Was ist die beste Chunk-Größe und Overlap für Papers? Sollte ich Sentence-basiert oder feste Token-Anzahl chunken?

2. **Metadaten**: Welche Metadaten sollte ich extrahieren und speichern? (Ich denke an: Dateiname, Pfad, Erstellungsdatum, Dokumenttyp, Seitenzahl, ...)

3. **Reranking**: Macht es Sinn, ein Cross-Encoder-Reranking zu implementieren oder ist das Overkill für meinen Use-Case?

4. **Updates**: Wie erkenne ich am besten, ob ein Dokument geändert wurde? File-Hash? Timestamp?

5. **Hybrid Search**: Lohnt sich die Implementierung von BM25 + semantischer Suche für bessere Ergebnisse bei exakten Fachbegriffen?

---

**Ziel**: Am Ende sollte ich ein funktionierendes System haben, das ich einfach starten kann, meine Dokumente-Ordner einmal indexiere, und dann über eine Web-UI semantisch durchsuchen kann. Der Code sollte modular und erweiterbar sein, sodass ich später Features hinzufügen kann.
