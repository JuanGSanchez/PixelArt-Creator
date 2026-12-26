<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE TS>
<TS version="2.1" language="de" sourcelanguage="en">
<context>
    <name>About_Dialog</name>
    <message>
        <location filename="../ui/about_dialog.py" line="280"/>
        <source>About PixelArt Creator</source>
        <extracomment>The dialog&apos;s fixed links, in the order shown (REQ-AV-UI-005).</extracomment>
        <translation>Über PixelArt Creator</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="281"/>
        <source>About PixelArt Creator dialog</source>
        <translation>Dialog „Über PixelArt Creator“</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="283"/>
        <source>PixelArt Creator icon</source>
        <translation>Symbol von PixelArt Creator</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="284"/>
        <source>Application name</source>
        <translation>Name der Anwendung</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="285"/>
        <source>Version:</source>
        <translation>Version:</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="286"/>
        <source>Application version</source>
        <translation>Version der Anwendung</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="287"/>
        <source>Licence:</source>
        <translation>Lizenz:</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="288"/>
        <source>Licence name</source>
        <translation>Name der Lizenz</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="289"/>
        <source>Environment:</source>
        <translation>Umgebung:</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="290"/>
        <source>Environment summary</source>
        <translation>Umgebungsübersicht</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="294"/>
        <source>Repository</source>
        <translation>Repository</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="295"/>
        <source>Documentation</source>
        <translation>Dokumentation</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="296"/>
        <source>Releases</source>
        <translation>Releases</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="307"/>
        <source>&amp;Copy</source>
        <translation>Kopieren</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="308"/>
        <source>Copy environment summary</source>
        <translation>Umgebungsübersicht kopieren</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="309"/>
        <source>C&amp;lose</source>
        <translation>Schließen</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="310"/>
        <source>Close the About dialog</source>
        <translation>Den Dialog „Über PixelArt Creator“ schließen</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="314"/>
        <source>unknown</source>
        <translation>unbekannt</translation>
    </message>
</context>
<context>
    <name>Asset_Library_Panel</name>
    <message>
        <location filename="../ui/asset_library_panel.py" line="162"/>
        <source>Broken reference</source>
        <extracomment>Emitted with the selected entry&apos;s ``asset_id`` (``&quot;&quot;`` when cleared). The active filter driven by the search panel (empty = full catalog).</extracomment>
        <translation>Defekte Referenz</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_panel.py" line="186"/>
        <source>Sprite</source>
        <translation>Sprite</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_panel.py" line="187"/>
        <source>Animation</source>
        <translation>Animation</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_panel.py" line="188"/>
        <source>Tileset</source>
        <translation>Tileset</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_panel.py" line="189"/>
        <source>Tilemap</source>
        <translation>Tilemap</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_panel.py" line="190"/>
        <source>Palette</source>
        <translation>Palette</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_panel.py" line="195"/>
        <source>Asset library</source>
        <translation>Asset-Bibliothek</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_panel.py" line="197"/>
        <source>Name</source>
        <translation>Name</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_panel.py" line="197"/>
        <source>Kind</source>
        <translation>Typ</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_panel.py" line="197"/>
        <source>Tags</source>
        <translation>Tags</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_panel.py" line="197"/>
        <source>Status</source>
        <translation>Status</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_panel.py" line="199"/>
        <source>Catalog assets</source>
        <translation>Assets im Katalog</translation>
    </message>
</context>
<context>
    <name>Asset_Library_Session</name>
    <message>
        <location filename="../ui/asset_library_actions.py" line="507"/>
        <source>Import asset artifact</source>
        <extracomment>Emitted after any change to the catalog (add / remove / tag do-undo) so the bound panels re-read and repaint. No payload — panels pull the fresh catalog. Emitted after the dependency graph is replaced so the dependency-graph view and the passive break surface re-read and repaint. No payload. Emitted after a registration action commits — carries the :class:`RegistrationOutcome` (REQ-P11-UI-017). Emitted when a registration action cannot commit — carries a translatable message; the catalog, store and revision history are all left unchanged (REQ-P11-UI-017). Emitted when the user cancels the registration prompt — cancelling is not a failure (REQ-P11-UI-017; RP-4). Emitted after a successful registration&apos;s derived dependency edges are computed (ruling P11-R6, REQ-P11-LOGIC-010 / REQ-P11-UI-018) — carries the **accumulated** edge set (this session&apos;s current graph edges plus the newly derived ones), because the bound consumer (:meth:`~pixelart_creator.ui.dependency_graph_view.Dependency_Graph_View. show_edges`) *replaces* the graph it is handed rather than merging into it. This session never calls :meth:`set_graph` itself and never imports the view — ``show_edges`` alone decides whether the accumulated set is accepted (and, on a closed cycle, rejected passively, the prior graph kept) — see ``main_window.py``&apos;s connection of this signal. Emitted after a single library artifact (``.pixasset``) is imported and merged + committed into the already-open library (ruling P11-R5, REQ-P11-UI-015/-016) — carries the imported ``Tuple[AssetDescriptor, ...]``. Emitted when a library-artifact import cannot commit — a translatable message; the catalog and store are unchanged. Emitted when the user cancels the &quot;Import asset artifact&quot; file dialog. Emitted after a chosen catalog subset is written to a library artifact file (REQ-P11-UI-016) — carries the destination path as ``str``. Emitted when a library-subset export cannot complete — a translatable message; no file is written. Emitted when the user cancels the &quot;Export asset artifact&quot; file dialog. Emitted after a project + its whole reference set is written to a ``.pixbundle`` file (the shipped :func:`~pixelart_creator.data.asset_export.export_project_bundle`, unchanged) — carries the destination path as ``str``. Emitted when a project-bundle export cannot complete — a translatable message; no file is written. Emitted when the user cancels the &quot;Export project bundle&quot; file dialog. Emitted after a ``.pixbundle`` is reconstructed into a new project directory (the shipped :func:`~pixelart_creator.data.asset_export.import_project_bundle`, unchanged) — carries the ``(Document, AssetCatalog)`` tuple. This session&apos;s own catalog is untouched: the bundle reconstructs a **new** project, never merging into the open library (plan Section 3.7). Emitted when a project-bundle import cannot complete — a translatable message; ``target_dir`` is left exactly as it was (the shipped function&apos;s own atomic-move guarantee). Emitted when the user cancels the &quot;Import project bundle&quot; file dialog. The shared undo stack the tag commands push onto (REQ-P11-UI-002). The durable catalog root once bound (REQ-P11-DATA-008); ``None`` until :meth:`bind_root` is called, so an unbound session stays purely in-memory. The content-addressable store the registration actions write blobs through, once bound; ``None`` until :meth:`bind_content_store`. The revision store the registration actions record through, once bound; ``None`` until :meth:`bind_revision_store`.</extracomment>
        <translation>Asset-Datei importieren</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="508"/>
        <location filename="../ui/asset_library_actions.py" line="571"/>
        <source>Asset artifact (*%1)</source>
        <translation>Asset-Datei (*%1)</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="519"/>
        <source>&quot;%1&quot; is a project bundle, not a single asset. Use &quot;Import project bundle…&quot; instead.</source>
        <translation>„%1“ ist ein Projektpaket, kein einzelnes Asset. Verwenden Sie stattdessen „Projektpaket importieren…“.</translation>
    </message>
    <message>
        <source>Import asset</source>
        <translation type="vanished">Asset importieren</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="524"/>
        <location filename="../ui/asset_library_actions.py" line="739"/>
        <source>Import Asset</source>
        <translation>Asset importieren</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="570"/>
        <source>Export asset artifact</source>
        <translation>Asset-Datei exportieren</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="625"/>
        <source>Export project bundle</source>
        <translation>Projektpaket exportieren</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="626"/>
        <location filename="../ui/asset_library_actions.py" line="683"/>
        <source>Project bundle (*%1)</source>
        <translation>Projektpaket (*%1)</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="682"/>
        <source>Import project bundle</source>
        <translation>Projektpaket importieren</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="733"/>
        <source>Could not import the asset: %1</source>
        <translation>Das Asset konnte nicht importiert werden: %1</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="744"/>
        <source>Could not export the asset: %1</source>
        <translation>Das Asset konnte nicht exportiert werden: %1</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="750"/>
        <source>Export Asset</source>
        <translation>Asset exportieren</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="1168"/>
        <source>Asset Registration</source>
        <translation>Asset-Registrierung</translation>
    </message>
    <message>
        <source>Export asset</source>
        <translation type="vanished">Asset exportieren</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="757"/>
        <source>Could not export the project bundle: %1</source>
        <translation>Das Projektpaket konnte nicht exportiert werden: %1</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="763"/>
        <source>Export Project Bundle</source>
        <translation>Projektpaket exportieren</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="770"/>
        <source>Could not import the project bundle: %1</source>
        <translation>Das Projektpaket konnte nicht importiert werden: %1</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="776"/>
        <source>Import Project Bundle</source>
        <translation>Projektpaket importieren</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="841"/>
        <source>There is no active selection to register.</source>
        <translation>Keine aktive Auswahl zum Registrieren vorhanden.</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="1162"/>
        <source>Could not register the asset: %1</source>
        <translation>Das Asset konnte nicht registriert werden: %1</translation>
    </message>
    <message>
        <source>Asset registration</source>
        <translation type="vanished">Asset-Registrierung</translation>
    </message>
</context>
<context>
    <name>Asset_Register_Dialog</name>
    <message numerus="yes">
        <location filename="../ui/asset_register_dialog.py" line="165"/>
        <source>Too many tags: %n given, %2 allowed.</source>
        <extracomment>Combo order = the five shipped kinds, in the vocabulary&apos;s own declaration order (``logic/asset_catalog.AssetKind`` — RP-1&apos;s &quot;five shipped kinds&quot;).</extracomment>
        <translation>
            <numerusform>Zu viele Tags: %n angegeben, %2 erlaubt.</numerusform>
            <numerusform>Zu viele Tags: %n angegeben, %2 erlaubt.</numerusform>
        </translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/asset_register_dialog.py" line="170"/>
        <source>Tag &quot;%1&quot; is too long (%n bytes allowed).</source>
        <translation>
            <numerusform>Tag „%1“ ist zu lang (%n Byte erlaubt).</numerusform>
            <numerusform>Tag „%1“ ist zu lang (%n Bytes erlaubt).</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="178"/>
        <source>Enter a name for this asset.</source>
        <translation>Geben Sie einen Namen für dieses Asset ein.</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="190"/>
        <source>Register Asset</source>
        <translation>Asset registrieren</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="191"/>
        <source>Asset registration prompt</source>
        <translation>Eingabeaufforderung zur Asset-Registrierung</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="193"/>
        <source>Name</source>
        <translation>Name</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="194"/>
        <source>Asset display name</source>
        <translation>Anzeigename des Assets</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="195"/>
        <source>Display name</source>
        <translation>Anzeigename</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="197"/>
        <source>Kind</source>
        <translation>Typ</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="198"/>
        <source>Asset kind</source>
        <translation>Asset-Typ</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="199"/>
        <source>Sprite</source>
        <translation>Sprite</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="200"/>
        <source>Animation</source>
        <translation>Animation</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="201"/>
        <source>Tileset</source>
        <translation>Tileset</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="202"/>
        <source>Tilemap</source>
        <translation>Tilemap</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="203"/>
        <source>Palette</source>
        <translation>Palette</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="205"/>
        <source>Tags</source>
        <translation>Tags</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="206"/>
        <source>Asset tags, comma-separated</source>
        <translation>Asset-Tags, durch Kommas getrennt</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="207"/>
        <source>Optional tags, comma-separated</source>
        <translation>Optionale Tags, durch Kommas getrennt</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="209"/>
        <source>Registration validation message</source>
        <translation>Meldung zur Registrierungsprüfung</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="213"/>
        <source>Register</source>
        <translation>Registrieren</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="214"/>
        <source>Register asset</source>
        <translation>Asset registrieren</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="217"/>
        <source>Cancel</source>
        <translation>Abbrechen</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="218"/>
        <source>Cancel registration</source>
        <translation>Registrierung abbrechen</translation>
    </message>
</context>
<context>
    <name>Asset_Reuse_Panel</name>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="254"/>
        <source>The selected asset is not available.</source>
        <extracomment>Columns of the in-project reference list (REQ-P11-UI-021 indicators). The selected asset row&apos;s ``asset_id`` is stashed on the name column (both trees). Column of the in-project reference list that shows the resolve state. Emitted with ``(asset_id, project)`` after a successful reference. Each open project&apos;s real, durable reference set (REQ-P11-UI-021), bound through :meth:`set_project_reference_set` or created empty by :meth:`add_project`. Never a predicate&apos;s own scratch state. In-project reference list — the resolve-state / shared-state indicators (REQ-P11-UI-021), over the *current* project&apos;s real reference set.</extracomment>
        <translation>Das ausgewählte Asset ist nicht verfügbar.</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="261"/>
        <source>Shared content for %1 is not available.</source>
        <translation>Geteilte Inhalte für %1 sind nicht verfügbar.</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="276"/>
        <source>%1 is already referenced in %2.</source>
        <translation>%1 wird bereits in %2 referenziert.</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="282"/>
        <source>Referenced %1 into %2.</source>
        <translation>%1 in %2 referenziert.</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="345"/>
        <location filename="../ui/asset_reuse_panel.py" line="408"/>
        <location filename="../ui/asset_reuse_panel.py" line="470"/>
        <location filename="../ui/asset_reuse_panel.py" line="484"/>
        <source>Shared</source>
        <translation>Geteilt</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="357"/>
        <location filename="../ui/asset_reuse_panel.py" line="425"/>
        <source>Referenced by another open project</source>
        <translation>Von einem anderen geöffneten Projekt referenziert</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="404"/>
        <source>In library</source>
        <translation>In Bibliothek</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="406"/>
        <source>Not found in library</source>
        <translation>Nicht in Bibliothek gefunden</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="421"/>
        <source>This reference could not be found in the local library.</source>
        <translation>Diese Referenz wurde in der lokalen Bibliothek nicht gefunden.</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/asset_reuse_panel.py" line="431"/>
        <source>%n unresolved reference(s) in this project.</source>
        <translation>
            <numerusform>%n nicht aufgelöste Referenz in diesem Projekt.</numerusform>
            <numerusform>%n nicht aufgelöste Referenzen in diesem Projekt.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="436"/>
        <source>All references resolve in the local library.</source>
        <translation>Alle Referenzen wurden in der lokalen Bibliothek aufgelöst.</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="452"/>
        <source>Sprite</source>
        <translation>Sprite</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="453"/>
        <source>Animation</source>
        <translation>Animation</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="454"/>
        <source>Tileset</source>
        <translation>Tileset</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="455"/>
        <source>Tilemap</source>
        <translation>Tilemap</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="456"/>
        <source>Palette</source>
        <translation>Palette</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="462"/>
        <source>Cross-project reuse</source>
        <translation>Projektübergreifende Wiederverwendung</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="463"/>
        <source>Project:</source>
        <translation>Projekt:</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="464"/>
        <source>Target project</source>
        <translation>Zielprojekt</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="465"/>
        <location filename="../ui/asset_reuse_panel.py" line="466"/>
        <source>New project name</source>
        <translation>Neuer Projektname</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="467"/>
        <source>Add Project</source>
        <translation>Projekt hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="468"/>
        <source>Add a project</source>
        <translation>Ein Projekt hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="470"/>
        <location filename="../ui/asset_reuse_panel.py" line="481"/>
        <source>Name</source>
        <translation>Name</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="470"/>
        <location filename="../ui/asset_reuse_panel.py" line="482"/>
        <source>Kind</source>
        <translation>Typ</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="470"/>
        <source>Projects</source>
        <translation>Projekte</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="472"/>
        <source>Shared assets</source>
        <translation>Geteilte Assets</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="473"/>
        <source>Reference into Project</source>
        <translation>In Projekt referenzieren</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="475"/>
        <source>Reference the selected asset into the project</source>
        <translation>Das ausgewählte Asset ins Projekt referenzieren</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="477"/>
        <source>Reuse status</source>
        <translation>Wiederverwendungsstatus</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="478"/>
        <source>References in this project:</source>
        <translation>Referenzen in diesem Projekt:</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="483"/>
        <source>Resolve state</source>
        <translation>Auflösungsstatus</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="488"/>
        <source>References in the current project</source>
        <translation>Referenzen im aktuellen Projekt</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="490"/>
        <source>Missing reference count</source>
        <translation>Anzahl fehlender Referenzen</translation>
    </message>
</context>
<context>
    <name>Asset_Search_Panel</name>
    <message>
        <location filename="../ui/asset_search_panel.py" line="133"/>
        <source>Sprite</source>
        <extracomment>The fixed display order of the kind combo (after the &quot;All kinds&quot; entry). Emitted with ``(name, tags, kind)`` whenever a control changes. ``name`` is a possibly-empty str, ``tags`` a list of str, ``kind`` an ``AssetKind`` or ``None``. The library panel consumes it via ``set_query``.</extracomment>
        <translation>Sprite</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="134"/>
        <source>Animation</source>
        <translation>Animation</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="135"/>
        <source>Tileset</source>
        <translation>Tileset</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="136"/>
        <source>Tilemap</source>
        <translation>Tilemap</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="137"/>
        <source>Palette</source>
        <translation>Palette</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="142"/>
        <source>Asset search and filter</source>
        <translation>Asset-Suche und -Filter</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="143"/>
        <source>Name:</source>
        <translation>Name:</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="144"/>
        <location filename="../ui/asset_search_panel.py" line="145"/>
        <source>Search by name</source>
        <translation>Nach Namen suchen</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="146"/>
        <source>Tags:</source>
        <translation>Tags:</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="147"/>
        <source>Filter by tags (comma-separated)</source>
        <translation>Nach Tags filtern (durch Kommas getrennt)</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="148"/>
        <source>Filter by tags</source>
        <translation>Nach Tags filtern</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="149"/>
        <source>Kind:</source>
        <translation>Typ:</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="150"/>
        <source>Filter by kind</source>
        <translation>Nach Typ filtern</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="151"/>
        <source>All kinds</source>
        <translation>Alle Typen</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="154"/>
        <source>Clear</source>
        <translation>Zurücksetzen</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="155"/>
        <source>Clear the search and filters</source>
        <translation>Suche und Filter zurücksetzen</translation>
    </message>
</context>
<context>
    <name>Asset_Tagging_Panel</name>
    <message>
        <location filename="../ui/asset_tagging_panel.py" line="124"/>
        <location filename="../ui/asset_tagging_panel.py" line="154"/>
        <source>Tagging</source>
        <extracomment>The asset whose tags are being edited (``&quot;&quot;`` when none is selected).</extracomment>
        <translation>Tagging</translation>
    </message>
    <message>
        <location filename="../ui/asset_tagging_panel.py" line="133"/>
        <source>Add tag &quot;%1&quot;</source>
        <translation>Tag „%1“ hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/asset_tagging_panel.py" line="163"/>
        <source>Remove tag &quot;%1&quot;</source>
        <translation>Tag „%1“ entfernen</translation>
    </message>
    <message>
        <location filename="../ui/asset_tagging_panel.py" line="198"/>
        <source>No asset selected</source>
        <translation>Kein Asset ausgewählt</translation>
    </message>
    <message>
        <location filename="../ui/asset_tagging_panel.py" line="201"/>
        <source>Tags for: %1</source>
        <translation>Tags für: %1</translation>
    </message>
    <message>
        <location filename="../ui/asset_tagging_panel.py" line="205"/>
        <source>Asset tagging</source>
        <translation>Asset-Tagging</translation>
    </message>
    <message>
        <location filename="../ui/asset_tagging_panel.py" line="206"/>
        <source>Asset tags</source>
        <translation>Asset-Tags</translation>
    </message>
    <message>
        <location filename="../ui/asset_tagging_panel.py" line="207"/>
        <location filename="../ui/asset_tagging_panel.py" line="208"/>
        <source>New tag</source>
        <translation>Neues Tag</translation>
    </message>
    <message>
        <location filename="../ui/asset_tagging_panel.py" line="209"/>
        <source>Add Tag</source>
        <translation>Tag hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/asset_tagging_panel.py" line="210"/>
        <source>Add tag to asset</source>
        <translation>Tag zum Asset hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/asset_tagging_panel.py" line="211"/>
        <source>Remove Tag</source>
        <translation>Tag entfernen</translation>
    </message>
    <message>
        <location filename="../ui/asset_tagging_panel.py" line="212"/>
        <source>Remove selected tag</source>
        <translation>Ausgewähltes Tag entfernen</translation>
    </message>
</context>
<context>
    <name>Asset_Update_Prompt_Dialog</name>
    <message>
        <location filename="../ui/asset_update_prompt.py" line="491"/>
        <source>Library Asset Updated</source>
        <extracomment>This dialog&apos;s own outcome vocabulary — distinct from the *persisted* three-value preference domain (``&quot;ask&quot;`` / ``&quot;always_pick_up&quot;`` / ``&quot;always_keep_referenced&quot;``, declared in ``logic/asset_references.ASSET_LIBRARY_EDIT``): an outcome is what THIS prompt resolved to for ONE edit; the preference is what to do about FUTURE edits without asking. **Promoted aliases (ADR-0062, ruling P11-R13 — same &quot;one definition of a control, aliases kept so no call site moves&quot; move ruling P11-R11 made for ``data/asset_catalog_io.py``&apos;s ``_safe_asset_id`` / ``_resolve_within``, applied here in the other direction):** the canonical outcome domain now lives in the logic layer, :data:`~pixelart_creator.logic.asset_edit_decisions.DECISION_PICK_UP` / :data:`~pixelart_creator.logic.asset_edit_decisions.DECISION_KEEP`, at byte-identical values — these two names are retained, unchanged, as aliases so every existing reference in this module and its callers still resolves without moving. The two non-default members of ``ASSET_LIBRARY_EDIT.domain`` this prompt writes through :func:`~pixelart_creator.logic.project_prefs.with_value` (the registered seam validates membership; nothing here re-derives the domain). One session-memory entry key: ``(asset_id, edit_token)``. ``edit_token`` is ``None`` when the caller has no content-hash identity to hand yet (see :meth:`Asset_Update_Prompt_Dialog.decide`) — two ``None``-token calls with the same ``asset_id`` are therefore treated as the SAME edit, which is the exact, disclosed limit of this session memory absent a real per-edit identity (module docstring boundary note). Emitted once a button is clicked, before the dialog closes: ``(outcome, dont_ask_again)``. For a caller driving the dialog non-modally (``open()``); :meth:`decide` does not need it. **Per-edit session memory** (extended by plan §3.11 (2b)): &quot;the same edit does not ask again&quot; for :meth:`decide` (``REQ-P11-UI-022``&apos;s own acceptance clause), scoped to one project&apos;s session bucket so a different project (:data:`ProjectPrefs`, ``SC-P11-UI-023-3``) is never affected by another project&apos;s session memory. Keyed by ``id(prefs)`` -&gt; ``(prefs, {edit_key: outcome})`` when no ``project_key`` is supplied (today&apos;s byte-for-byte behaviour — the snapshot itself is held strongly alongside its id so a *live* entry&apos;s id can never be reused by an unrelated, later ``ProjectPrefs`` object, an ``is`` check on lookup is the defensive second line); keyed by the caller-supplied ``project_key`` (a ``str``) instead when one is given — the production route (``ui/main_window.py``, plan §3.11 (2b)), because ``document.prefs`` is *replaced* on any confirmation-preference toggle (``ui/project_prefs_actions.py:165/175``), which would silently orphan an ``id(prefs)``-keyed bucket. This dict itself is still in-memory, per-process runtime state — it is never itself written to disk, and it is never written through ``logic/project_prefs.py`` (that seam is reserved for the &quot;Don&apos;t ask again&quot; preference, ``REQ-P11-UI-023``, a materially different, explicit, durable choice). **Corrected (ADR-0062, ruling P11-R13):** this bucket is no longer the *only* record of an unticked decision — it can be **hydrated** at the start of a session from the durable, per-edit ledger (:class:`~pixelart_creator.logic.asset_edit_decisions.AssetEditDecisions`) via :meth:`prime_session`, and every fresh decision made through :meth:`decide` is handed to that method&apos;s optional ``on_decided`` callback so the caller can persist it (the write-ahead journal / the project-file save) — this module performs no I/O of its own; it only calls out. Disclosed cost, unchanged: a decided ``ProjectPrefs`` snapshot (or a live ``project_key`` bucket) is retained for the life of the process; call :meth:`forget_session` when a project closes to release it.</extracomment>
        <translation>Bibliotheks-Asset aktualisiert</translation>
    </message>
    <message>
        <location filename="../ui/asset_update_prompt.py" line="492"/>
        <source>Library asset updated confirmation</source>
        <translation>Bestätigung: Bibliotheks-Asset aktualisiert</translation>
    </message>
    <message>
        <location filename="../ui/asset_update_prompt.py" line="493"/>
        <source>this asset</source>
        <translation>dieses Asset</translation>
    </message>
    <message>
        <location filename="../ui/asset_update_prompt.py" line="496"/>
        <source>The library asset &quot;%1&quot; has changed since your project last referenced it. Pick up the change, or keep the version your project already references?</source>
        <translation>Das Bibliotheks-Asset „%1“ hat sich seit der letzten Referenzierung durch Ihr Projekt geändert. Möchten Sie die Änderung übernehmen oder die bereits referenzierte Version beibehalten?</translation>
    </message>
    <message>
        <location filename="../ui/asset_update_prompt.py" line="501"/>
        <source>Library edit notice</source>
        <translation>Hinweis zur Bibliotheksänderung</translation>
    </message>
    <message>
        <location filename="../ui/asset_update_prompt.py" line="502"/>
        <source>Don&apos;t ask again</source>
        <translation>Nicht erneut fragen</translation>
    </message>
    <message>
        <location filename="../ui/asset_update_prompt.py" line="504"/>
        <source>Remember this choice for future edits of this asset</source>
        <translation>Diese Wahl für künftige Änderungen an diesem Asset merken</translation>
    </message>
    <message>
        <location filename="../ui/asset_update_prompt.py" line="506"/>
        <source>Pick Up the Change</source>
        <translation>Änderung übernehmen</translation>
    </message>
    <message>
        <location filename="../ui/asset_update_prompt.py" line="508"/>
        <source>Pick up the library asset&apos;s change</source>
        <translation>Die Änderung des Bibliotheks-Assets übernehmen</translation>
    </message>
    <message>
        <location filename="../ui/asset_update_prompt.py" line="510"/>
        <source>Keep the Referenced Version</source>
        <translation>Referenzierte Version beibehalten</translation>
    </message>
    <message>
        <location filename="../ui/asset_update_prompt.py" line="512"/>
        <source>Keep the version this project already references</source>
        <translation>Die Version beibehalten, die dieses Projekt bereits referenziert</translation>
    </message>
</context>
<context>
    <name>Asset_Version_Browser</name>
    <message>
        <location filename="../ui/asset_version_browser.py" line="194"/>
        <source>%1 (current)</source>
        <extracomment>The selected row&apos;s revision ``content_hash`` is stashed on the order column. How many leading characters of a content hash the browser shows (the full hash is kept on the tooltip / item data — this is display abbreviation only, not identity). Emitted with the new head&apos;s ``content_hash`` after a successful restore (so a caller / test can react); no payload semantics beyond the reinstated head hash. The asset whose revisions are shown (``&quot;&quot;`` when none is selected).</extracomment>
        <translation>%1 (aktuell)</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="195"/>
        <location filename="../ui/asset_version_browser.py" line="240"/>
        <source>(unknown)</source>
        <translation>(unbekannt)</translation>
    </message>
    <message>
        <source>Version history</source>
        <translation type="vanished">Versionsverlauf</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="234"/>
        <location filename="../ui/asset_version_browser.py" line="260"/>
        <location filename="../ui/asset_version_browser.py" line="276"/>
        <source>Version History</source>
        <translation>Versionsverlauf</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/asset_version_browser.py" line="242"/>
        <source>Revision %1 — %n bytes, marker %3, author %4</source>
        <translation>
            <numerusform>Revision %1 – %n Byte, Marker %3, Autor %4</numerusform>
            <numerusform>Revision %1 – %n Bytes, Marker %3, Autor %4</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="332"/>
        <location filename="../ui/asset_version_browser.py" line="337"/>
        <source>Revisions of: %1</source>
        <translation>Revisionen von: %1</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="340"/>
        <source>No asset selected</source>
        <translation>Kein Asset ausgewählt</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="344"/>
        <source>Asset version browser</source>
        <translation>Asset-Versionsbrowser</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="346"/>
        <source>#</source>
        <translation>#</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="346"/>
        <source>Created</source>
        <translation>Erstellt</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="346"/>
        <source>Author</source>
        <translation>Autor</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="346"/>
        <source>Content</source>
        <translation>Inhalt</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="348"/>
        <source>Asset revisions</source>
        <translation>Asset-Revisionen</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="349"/>
        <source>Revision details</source>
        <translation>Revisionsdetails</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="350"/>
        <source>Inspect</source>
        <translation>Ansehen</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="351"/>
        <source>Inspect selected revision</source>
        <translation>Ausgewählte Revision ansehen</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="352"/>
        <source>Restore</source>
        <translation>Wiederherstellen</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="354"/>
        <source>Restore selected revision as a new head</source>
        <translation>Ausgewählte Revision als neue aktuelle Revision wiederherstellen</translation>
    </message>
</context>
<context>
    <name>Assistant_Dock</name>
    <message>
        <location filename="../ui/assistant_dock.py" line="160"/>
        <source>No AI provider is configured. Use Configure… to set an endpoint and API key.</source>
        <extracomment>Provider of the active document (``None`` when no document tab is open). Provider of the current chat backend (a configured ``data/llm`` adapter, or ``None`` when the user has not configured a provider). Probed fresh on each send so a config change takes effect immediately; ``ui/`` never sees a provider/HTTP type. ``(commands, label)`` — the turn&apos;s ordered, unapplied reversible commands and a translatable undo label; the host wraps them in one ``AssistantCommand``. How many transcript messages have already been rendered (render the tail).</extracomment>
        <translation>Es ist kein KI-Anbieter konfiguriert. Legen Sie mit „Konfigurieren…“ einen Endpunkt und einen API-Schlüssel fest.</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="168"/>
        <source>Open a document before chatting with the assistant.</source>
        <translation>Öffnen Sie ein Dokument, bevor Sie mit dem Assistenten chatten.</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="185"/>
        <source>Assistant edit</source>
        <translation>Assistentenbearbeitung</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="191"/>
        <source>Assistant error: {0}</source>
        <translation>Assistentenfehler: {0}</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="211"/>
        <source>Confirm assistant action</source>
        <translation>Aktion des Assistenten bestätigen</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="214"/>
        <source>The assistant wants to run &quot;{0}&quot;, which cannot be reliably undone. Allow it?</source>
        <translation>Der Assistent möchte „{0}“ ausführen, was sich nicht zuverlässig rückgängig machen lässt. Zulassen?</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="231"/>
        <source>Provider configuration saved.</source>
        <translation>Anbieterkonfiguration gespeichert.</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="240"/>
        <source>Working…</source>
        <translation>Wird bearbeitet…</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="253"/>
        <source>You</source>
        <translation>Sie</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="256"/>
        <source>Assistant</source>
        <translation>Assistent</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="257"/>
        <source>(taking an action…)</source>
        <translation>(führt eine Aktion aus…)</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="259"/>
        <source>Action</source>
        <translation>Aktion</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="289"/>
        <source>AI Assistant</source>
        <translation>KI-Assistent</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="290"/>
        <source>AI assistant chat</source>
        <translation>Chat mit dem KI-Assistenten</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="291"/>
        <source>Assistant conversation</source>
        <translation>Unterhaltung mit dem Assistenten</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="292"/>
        <source>Message to the assistant</source>
        <translation>Nachricht an den Assistenten</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="293"/>
        <source>Ask the assistant to edit…</source>
        <translation>Assistenten um eine Bearbeitung bitten…</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="294"/>
        <source>Send</source>
        <translation>Senden</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="295"/>
        <source>Send message</source>
        <translation>Nachricht senden</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="296"/>
        <source>Configure…</source>
        <translation>Konfigurieren…</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="297"/>
        <source>Configure AI provider</source>
        <translation>KI-Anbieter konfigurieren</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="298"/>
        <source>Assistant working indicator</source>
        <translation>Aktivitätsanzeige des Assistenten</translation>
    </message>
</context>
<context>
    <name>Batch_Export_Panel</name>
    <message>
        <location filename="../ui/batch_export_panel.py" line="160"/>
        <source>%1 — done</source>
        <extracomment>Optional provider returning the document to export against (the active tab).</extracomment>
        <translation>%1 – fertig</translation>
    </message>
    <message>
        <location filename="../ui/batch_export_panel.py" line="167"/>
        <source>%1 — failed: %2</source>
        <translation>%1 – fehlgeschlagen: %2</translation>
    </message>
    <message>
        <location filename="../ui/batch_export_panel.py" line="190"/>
        <source>Add Target…</source>
        <translation>Ziel hinzufügen…</translation>
    </message>
    <message>
        <location filename="../ui/batch_export_panel.py" line="191"/>
        <source>Remove</source>
        <translation>Entfernen</translation>
    </message>
    <message>
        <location filename="../ui/batch_export_panel.py" line="192"/>
        <source>Export All</source>
        <translation>Alle exportieren</translation>
    </message>
    <message>
        <location filename="../ui/batch_export_panel.py" line="193"/>
        <source>Cancel</source>
        <translation>Abbrechen</translation>
    </message>
    <message>
        <location filename="../ui/batch_export_panel.py" line="194"/>
        <source>Batch export</source>
        <translation>Stapelexport</translation>
    </message>
    <message>
        <location filename="../ui/batch_export_panel.py" line="195"/>
        <source>Batch export targets</source>
        <translation>Ziele des Stapelexports</translation>
    </message>
    <message>
        <location filename="../ui/batch_export_panel.py" line="196"/>
        <source>Batch export progress</source>
        <translation>Fortschritt des Stapelexports</translation>
    </message>
    <message>
        <location filename="../ui/batch_export_panel.py" line="197"/>
        <source>Add export target</source>
        <translation>Exportziel hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/batch_export_panel.py" line="198"/>
        <source>Remove export target</source>
        <translation>Exportziel entfernen</translation>
    </message>
    <message>
        <location filename="../ui/batch_export_panel.py" line="199"/>
        <source>Export all targets</source>
        <translation>Alle Exportziele exportieren</translation>
    </message>
    <message>
        <location filename="../ui/batch_export_panel.py" line="200"/>
        <source>Cancel batch export</source>
        <translation>Stapelexport abbrechen</translation>
    </message>
</context>
<context>
    <name>Batch_Recolour_Panel</name>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="172"/>
        <source>Running…</source>
        <extracomment>Combo indices for the mapping mode (module-local UI enumeration). Upper bound for the index spin boxes — the widest palette a buffer can address (a display range for the spin control, not a domain tuning value). ``(ops, label)`` — the host should dispatch the ``batch_recolour`` op on the worker as one undoable grouped command (REQ-P8-UI-006/-009). Each pair is ``(src, dst)`` — ints for index mode, RGBA tuples for colour mode. Kept parallel to the visible list.</extracomment>
        <translation>Wird ausgeführt…</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="174"/>
        <source>Done</source>
        <translation>Fertig</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="175"/>
        <source>Idle</source>
        <translation>Inaktiv</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="213"/>
        <source>Pick a colour</source>
        <translation>Farbe auswählen</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="222"/>
        <source>From: %1</source>
        <translation>Von: %1</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="225"/>
        <source>To: %1</source>
        <translation>Nach: %1</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="238"/>
        <source>%1 → %2</source>
        <translation>%1 → %2</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="268"/>
        <source>Batch Recolour</source>
        <translation>Stapelumfärbung</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="289"/>
        <source>Mapping:</source>
        <translation>Zuordnung:</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="290"/>
        <source>Index remap</source>
        <translation>Indexneuzuordnung</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="291"/>
        <source>Colour remap</source>
        <translation>Farbneuzuordnung</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="292"/>
        <source>Frame:</source>
        <translation>Frame:</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="293"/>
        <source>Add Pair</source>
        <translation>Paar hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="294"/>
        <source>Remove</source>
        <translation>Entfernen</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="295"/>
        <source>Apply Batch Recolour</source>
        <translation>Stapelumfärbung anwenden</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="297"/>
        <source>Batch recolour</source>
        <translation>Stapelumfärbung</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="298"/>
        <source>Recolour mapping mode</source>
        <translation>Modus der Umfärbungszuordnung</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="299"/>
        <source>Target frame index</source>
        <translation>Ziel-Frame-Index</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="300"/>
        <source>Source palette index</source>
        <translation>Quell-Palettenindex</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="301"/>
        <source>Destination palette index</source>
        <translation>Ziel-Palettenindex</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="302"/>
        <source>Pick source colour</source>
        <translation>Quellfarbe auswählen</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="303"/>
        <source>Pick destination colour</source>
        <translation>Zielfarbe auswählen</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="304"/>
        <source>Recolour mapping pairs</source>
        <translation>Zuordnungspaare der Umfärbung</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="305"/>
        <source>Add a recolour pair</source>
        <translation>Umfärbungspaar hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="306"/>
        <source>Remove the selected pair</source>
        <translation>Ausgewähltes Paar entfernen</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="307"/>
        <source>Apply the batch recolour</source>
        <translation>Stapelumfärbung anwenden</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="308"/>
        <source>Progress</source>
        <translation>Fortschritt</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="309"/>
        <source>Batch recolour progress</source>
        <translation>Fortschritt der Stapelumfärbung</translation>
    </message>
</context>
<context>
    <name>Branch_Diff_Dialog</name>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="214"/>
        <source>Metadata changes</source>
        <extracomment>The four op-tier groups, fixed display order (``REQ-P10-UI-016``) — matches ``branch_diff._CLASS_RANK``&apos;s declaration order (metadata, layer_attr, layer_order, raster; ``convergence.py:228``). Emitted with ``source_name`` when the user activates *Continue to merge*. This view performs **no** merge itself (``REQ-P10-UI-018``) — the caller runs the unchanged ``Branching_Session.merge_to_mainline`` (the same shipped path the panel&apos;s own Merge button uses, ``REQ-P10-UI-019``).</extracomment>
        <translation>Metadatenänderungen</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="215"/>
        <source>Layer attribute changes</source>
        <translation>Änderungen an Ebenenattributen</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="216"/>
        <source>Layer order changes</source>
        <translation>Änderungen der Ebenenreihenfolge</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="217"/>
        <source>Raster (pixel) changes</source>
        <translation>Rasterbild-Änderungen (Pixel)</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="229"/>
        <source>Metadata &apos;{key}&apos; set to &apos;{value}&apos;</source>
        <translation>Metadaten „{key}“ auf „{value}“ gesetzt</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="233"/>
        <source>Frame {frame}, layer {layer}: {attr} = {value}</source>
        <translation>Frame {frame}, Ebene {layer}: {attr} = {value}</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="237"/>
        <source>Frame {frame}: layer order changed</source>
        <translation>Frame {frame}: Ebenenreihenfolge geändert</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="242"/>
        <source>Frame {frame}, layer {layer}: tile ({tile_x}, {tile_y})</source>
        <translation>Frame {frame}, Ebene {layer}: Tile ({tile_x}, {tile_y})</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="277"/>
        <source>Frame {frame}, layer {layer}: ({x}, {y}) {width}×{height}</source>
        <translation>Frame {frame}, Ebene {layer}: ({x}, {y}) {width}×{height}</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="304"/>
        <source>Diff: &apos;{source}&apos; vs &apos;{target}&apos;</source>
        <translation>Vergleich: „{source}“ gegen „{target}“</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="308"/>
        <location filename="../ui/branch_diff_dialog.py" line="309"/>
        <source>Branch diff</source>
        <translation>Branch-Vergleich</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="312"/>
        <source>Comparing branch &apos;{source}&apos; (source) against &apos;{target}&apos; (target). This is a snapshot taken now — the merge has not happened yet.</source>
        <translation>Branch „{source}“ (Quelle) wird mit „{target}“ (Ziel) verglichen. Dies ist eine aktuelle Momentaufnahme – die Zusammenführung hat noch nicht stattgefunden.</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="317"/>
        <source>Diff basis</source>
        <translation>Vergleichsgrundlage</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="322"/>
        <source>Checked: the recorded changes account for everything on this branch.</source>
        <translation>Geprüft: Die aufgezeichneten Änderungen erklären alles in diesem Branch.</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="329"/>
        <source>Warning: some changes on this branch are not recorded and will not be merged. {detail}</source>
        <translation>Warnung: Einige Änderungen in diesem Branch sind nicht aufgezeichnet und werden nicht zusammengeführt. {detail}</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="333"/>
        <source>Supervision result</source>
        <translation>Prüfergebnis</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="336"/>
        <source>States whether the recorded operation log explains every change on this branch&apos;s live document.</source>
        <translation>Gibt an, ob das aufgezeichnete Operationsprotokoll jede Änderung am aktuellen Dokument dieses Branches erklärt.</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="343"/>
        <source>This branch has no changes to merge.</source>
        <translation>Dieser Branch enthält keine zusammenzuführenden Änderungen.</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="355"/>
        <source>No changes.</source>
        <translation>Keine Änderungen.</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/branch_diff_dialog.py" line="357"/>
        <source>%n change(s).</source>
        <translation>
            <numerusform>%n Änderung.</numerusform>
            <numerusform>%n Änderungen.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="359"/>
        <source>{title} list</source>
        <translation>Liste: {title}</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/branch_diff_dialog.py" line="361"/>
        <source>%n entries.</source>
        <translation>
            <numerusform>%n Eintrag.</numerusform>
            <numerusform>%n Einträge.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="363"/>
        <source>Affected regions</source>
        <translation>Betroffene Bereiche</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="366"/>
        <source>Each region is reported at the whole {tile}×{tile} pixel tile granularity — a one-pixel change still covers a full tile here.</source>
        <translation>Jeder Bereich wird in ganzen Tiles von {tile}×{tile} Pixeln gemeldet – eine Änderung von einem Pixel betrifft hier ein ganzes Tile.</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="371"/>
        <source>Affected regions list</source>
        <translation>Liste der betroffenen Bereiche</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/branch_diff_dialog.py" line="373"/>
        <source>%n regions.</source>
        <translation>
            <numerusform>%n Bereich.</numerusform>
            <numerusform>%n Bereiche.</numerusform>
        </translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/branch_diff_dialog.py" line="378"/>
        <source>%n operation(s) total, across %2 distinct target(s).</source>
        <translation>
            <numerusform>Insgesamt %n Operation, Anzahl verschiedener Ziele: %2.</numerusform>
            <numerusform>Insgesamt %n Operationen, Anzahl verschiedener Ziele: %2.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="383"/>
        <source>Divergence total</source>
        <translation>Gesamtzahl der Abweichungen</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="385"/>
        <source>Continue to Merge</source>
        <translation>Weiter zur Zusammenführung</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="386"/>
        <source>Continue to merge</source>
        <translation>Weiter zur Zusammenführung</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="389"/>
        <source>Performs the same conflict-free merge as the branching panel&apos;s Merge control.</source>
        <translation>Führt dieselbe konfliktfreie Zusammenführung aus wie die Schaltfläche „Zusammenführen“ im Branching-Bedienfeld.</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="393"/>
        <location filename="../ui/branch_diff_dialog.py" line="394"/>
        <source>Close</source>
        <translation>Schließen</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="396"/>
        <source>Closes this view without merging or changing anything.</source>
        <translation>Schließt diese Ansicht, ohne etwas zusammenzuführen oder zu ändern.</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="408"/>
        <source>frames {frames}</source>
        <translation>Frames {frames}</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="414"/>
        <source>layers {layers}</source>
        <translation>Ebenen {layers}</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="422"/>
        <source>attributes {attrs}</source>
        <translation>Attribute {attrs}</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="431"/>
        <source>metadata keys {keys}</source>
        <translation>Metadatenschlüssel {keys}</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="437"/>
        <source>tiles {tiles}</source>
        <translation>Tiles {tiles}</translation>
    </message>
</context>
<context>
    <name>Branching_Panel</name>
    <message>
        <location filename="../ui/branching_panel.py" line="364"/>
        <location filename="../ui/branching_panel.py" line="378"/>
        <location filename="../ui/branching_panel.py" line="395"/>
        <source>Branch</source>
        <extracomment>The reserved name of the always-present mainline branch. emitted when the set of branches changed (create / merge). ``(name,)`` — the active branch changed. ``(document,)`` — a branch was materialised/merged; the caller loads it into the active tab (a whole Qt-free :class:`~pixelart_creator.logic.document.Document`). ``(summary,)`` — a merge completed conflict-free; carries a translatable-ready outcome summary the panel surfaces (REQ-P10-UI-012). The Document object the active branch&apos;s edits actually land on — the same instance the caller (``ui/main_window.py``) mutates in place, so a raster trace&apos;s tile bytes are always read post-edit (plan §8.2). ``None`` until a base document is set. ``(name,)`` — the user activated the open-diff affordance for the selected feature branch (REQ-P10-UI-014). The caller (``ui/main_window.py``) supplies the active tab&apos;s live ``Document`` to ``logic/branch_diff.supervise`` and, once ``ui/branch_diff_dialog.py`` exists, opens the pre-merge diff view from it.</extracomment>
        <translation>Branch</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="365"/>
        <source>Open a project first.</source>
        <translation>Öffnen Sie zuerst ein Projekt.</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="369"/>
        <location filename="../ui/branching_panel.py" line="499"/>
        <source>New Branch</source>
        <translation>Neuer Branch</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="369"/>
        <source>Branch name:</source>
        <translation>Branch-Name:</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="412"/>
        <location filename="../ui/branching_panel.py" line="503"/>
        <source>Merge</source>
        <translation>Zusammenführen</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/branching_panel.py" line="442"/>
        <source>Merged branch &apos;{name}&apos; (%n edits) into mainline — conflict-free.</source>
        <translation>
            <numerusform>Branch „{name}“ (%n Bearbeitung) konfliktfrei in den Hauptzweig zusammengeführt.</numerusform>
            <numerusform>Branch „{name}“ (%n Bearbeitungen) konfliktfrei in den Hauptzweig zusammengeführt.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="456"/>
        <source>{name} (active)</source>
        <translation>{name} (aktiv)</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="475"/>
        <source>Open the pre-merge diff for the selected branch.</source>
        <translation>Öffnen Sie den Vergleich vor der Zusammenführung für den ausgewählten Branch.</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="479"/>
        <source>Disabled: open a project first.</source>
        <translation>Deaktiviert: Öffnen Sie zuerst ein Projekt.</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="484"/>
        <source>Disabled: select a feature branch, not mainline, to view its diff.</source>
        <translation>Deaktiviert: Wählen Sie einen Feature-Branch statt des Hauptzweigs, um dessen Vergleich anzuzeigen.</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="491"/>
        <source>Branching</source>
        <translation>Branching</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="494"/>
        <source>Branch the project to edit a variation independently, then merge it back. Merges are conflict-free.</source>
        <translation>Verzweigen Sie das Projekt, um eine Variante unabhängig zu bearbeiten, und führen Sie sie anschließend wieder zusammen. Zusammenführungen sind konfliktfrei.</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="498"/>
        <source>Branches</source>
        <translation>Branches</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="500"/>
        <source>Create a new branch</source>
        <translation>Neuen Branch erstellen</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="501"/>
        <source>Switch</source>
        <translation>Wechseln</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="502"/>
        <source>Switch to the selected branch</source>
        <translation>Zum ausgewählten Branch wechseln</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="505"/>
        <source>Merge the selected branch into mainline</source>
        <translation>Ausgewählten Branch in den Hauptzweig zusammenführen</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="507"/>
        <source>Open Diff</source>
        <translation>Vergleich öffnen</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="509"/>
        <source>Open the pre-merge diff for the selected branch</source>
        <translation>Vergleich vor der Zusammenführung für den ausgewählten Branch öffnen</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="511"/>
        <source>Merge outcome</source>
        <translation>Ergebnis der Zusammenführung</translation>
    </message>
</context>
<context>
    <name>Canvas_Size_Dialog</name>
    <message>
        <location filename="../ui/canvas_size_dialog.py" line="79"/>
        <source>Canvas Size</source>
        <translation>Arbeitsflächengröße</translation>
    </message>
    <message>
        <location filename="../ui/canvas_size_dialog.py" line="80"/>
        <source>Canvas size dialog</source>
        <translation>Dialog zur Arbeitsflächengröße</translation>
    </message>
    <message>
        <location filename="../ui/canvas_size_dialog.py" line="81"/>
        <source>Target canvas width in pixels</source>
        <translation>Zielbreite der Arbeitsfläche in Pixeln</translation>
    </message>
    <message>
        <location filename="../ui/canvas_size_dialog.py" line="82"/>
        <source>Target canvas height in pixels</source>
        <translation>Zielhöhe der Arbeitsfläche in Pixeln</translation>
    </message>
    <message>
        <location filename="../ui/canvas_size_dialog.py" line="83"/>
        <source>Width (px)</source>
        <translation>Breite (px)</translation>
    </message>
    <message>
        <location filename="../ui/canvas_size_dialog.py" line="84"/>
        <source>Height (px)</source>
        <translation>Höhe (px)</translation>
    </message>
</context>
<context>
    <name>Canvas_View</name>
    <message>
        <location filename="../ui/canvas_view.py" line="319"/>
        <location filename="../ui/canvas_view.py" line="1451"/>
        <source>Canvas</source>
        <extracomment>Platform name reported by Qt when running without a windowing system. Emitted with the current zoom scale after any zoom change. Emitted with the buffer ``(x, y)`` when the canvas is right-clicked (seam). Emitted with the picked RGBA tuple when the colour-picker sets a colour. Emitted ``(is_active, is_copy)`` when a floating move/copy state changes (drives the shell&apos;s copy-mode status hint, REQ-P2-UI-032/-036). Emitted when a paint/mask-edit stroke is refused because the node it would change (active layer, or the layer or group whose mask is edited) is locked (D-05); the shell surfaces a &quot;layer is locked&quot; notice. Emitted when a left-click lands outside the active document&apos;s bounds (FIX 5, 2026-08-24 field defect): a click there must not arm a stroke, and must not fail silently — the shell surfaces a notice, following the ``lockedLayerEditRejected`` precedent exactly. Emitted when a paint/mask-edit is refused because the active layer is a REFERENCE or SMART layer (REQ-P3-UI-006 clause 5: non-editable targets are three classes, not two — locked, reference, and smart — and every one of them must be surfaced, never silently swallowed). Distinct from ``lockedLayerEditRejected`` so the shell can show the right notice; ``is_active_editable()`` returns ``False`` for all three classes, and this signal covers the two this view previously dropped on the floor. Emitted when a tool ran (the guards passed) but produced no pixel change — e.g. a flood fill on a region that already holds the picked colour (REQ-P1-UI-014), or a pencil placed on a pixel that already holds it — so no undo entry was pushed. An explicit, deliberate gesture (a completed colour-hub pick, REQ-P3-UI-006 clause 6) must never answer with silence even when it changed nothing. Emitted with the target frame index a ``Ctrl``+wheel / ``Ctrl``+middle- click frame gesture resolved to (REQ-IS-UI-010/-014); the shell routes it through the shipped frame-selection path. Pushes no command — frame navigation is view state (CL-13). Emitted when a confirmed ``Ctrl``+left-click (no floating move live) should add a frame after the active one (REQ-IS-UI-016); the shell builds and pushes the shipped undoable ``make_add_frame_command``. The three selection tools whose Shift/Alt modifiers stay the shipped add/subtract combine gesture (REQ-IS-UI-015) — Shift+drag pans for every other tool. Mirrors ``Main_Window._SELECTION_ENTRY_TOOL_IDS``. The wrapper every :class:`~pixelart_creator.ui.tools.base.ToolContext` is actually built with (see :class:`_RecordingUndoStack`); reads ``self._undo_stack``/``self._record_trace``/``self._recording_document`` live at each push, so `set_undo_stack`/`set_recording` need not rebuild it. A middle press awaiting the click/drag verdict (REQ-IS-UI-011): ``True`` between a middle press and either its release under ``CLICK_DRAG_THRESHOLD_PX`` (a click) or its promotion to ``_panning`` once the cursor travels past the threshold (a drag). A ``Ctrl``+left press awaiting the click/drag verdict (REQ-IS-UI-016, mirrors ``_middle_pending``): ``True`` between the press and either its release under ``CLICK_DRAG_THRESHOLD_PX`` (adds a frame) or its promotion to an ordinary paint/floating-move drag once the cursor travels past the threshold. The persisted Favourites model a plain wheel notch / unmodified middle click travel (REQ-IS-UI-008/-012); ``None`` until the shell binds one via :meth:`set_favourites_model`. The ``timestamp()`` of the RightButton press currently being dispatched through ``_menu_hook``, ``None`` for the keyboard (Menu key / Shift+F10) trigger. Consumed once via :meth:`pop_pending_right_press_timestamp` — deliberately NOT threaded as a third positional argument to ``_menu_hook`` itself, so the hook&apos;s signature (``Callable[[int, int], None]``) and every existing 2-argument hook (tests included) stay unchanged. Live mirror-centre override fed to ``logic.symmetry.mirror`` via each stroke&apos;s :class:`ToolContext` (D-28/CF-93); ``None`` keeps the shipped canvas-centre default. Fed by the shell&apos;s Symmetry_Panel. The guide currently being dragged (D-11), or ``None``. Raw (pre-snap) scene point at the start of the current stroke — the perspective direction-lock anchor (``logic.grids.perspective_snap``).</extracomment>
        <translation>Arbeitsfläche</translation>
    </message>
    <message>
        <location filename="../ui/canvas_view.py" line="321"/>
        <location filename="../ui/canvas_view.py" line="1453"/>
        <source>Pixel canvas: left-click to paint, middle-drag to pan</source>
        <translation>Pixelarbeitsfläche: Linksklick zum Malen, Ziehen mit der mittleren Maustaste zum Verschieben</translation>
    </message>
    <message>
        <location filename="../ui/canvas_view.py" line="1343"/>
        <source>Remove guide</source>
        <translation>Hilfslinie entfernen</translation>
    </message>
    <message>
        <location filename="../ui/canvas_view.py" line="1354"/>
        <source>No canvas actions yet</source>
        <translation>Noch keine Aktionen für die Arbeitsfläche</translation>
    </message>
</context>
<context>
    <name>Cel_Overwrite_Dialog</name>
    <message>
        <location filename="../ui/cel_overwrite_dialog.py" line="69"/>
        <source>Overwrite Existing Cel?</source>
        <translation>Vorhandenes Cel überschreiben?</translation>
    </message>
    <message>
        <location filename="../ui/cel_overwrite_dialog.py" line="70"/>
        <source>Overwrite existing cel confirmation</source>
        <translation>Bestätigung: Vorhandenes Cel überschreiben</translation>
    </message>
    <message>
        <location filename="../ui/cel_overwrite_dialog.py" line="73"/>
        <source>The destination cell already has a drawing on it. Proceeding replaces that drawing. This can be undone.</source>
        <translation>Die Zielzelle enthält bereits eine Zeichnung. Wenn Sie fortfahren, wird sie ersetzt. Dies lässt sich rückgängig machen.</translation>
    </message>
    <message>
        <location filename="../ui/cel_overwrite_dialog.py" line="77"/>
        <source>Overwrite warning</source>
        <translation>Warnung zum Überschreiben</translation>
    </message>
    <message>
        <location filename="../ui/cel_overwrite_dialog.py" line="78"/>
        <source>Don&apos;t ask again for this project</source>
        <translation>Für dieses Projekt nicht erneut fragen</translation>
    </message>
    <message>
        <location filename="../ui/cel_overwrite_dialog.py" line="80"/>
        <source>Suppress this confirmation for the current project</source>
        <translation>Diese Bestätigung für das aktuelle Projekt unterdrücken</translation>
    </message>
    <message>
        <location filename="../ui/cel_overwrite_dialog.py" line="84"/>
        <location filename="../ui/cel_overwrite_dialog.py" line="85"/>
        <source>Overwrite</source>
        <translation>Überschreiben</translation>
    </message>
    <message>
        <location filename="../ui/cel_overwrite_dialog.py" line="88"/>
        <location filename="../ui/cel_overwrite_dialog.py" line="89"/>
        <source>Cancel</source>
        <translation>Abbrechen</translation>
    </message>
</context>
<context>
    <name>Colour_Cycling_Panel</name>
    <message>
        <location filename="../ui/colour_cycling_panel.py" line="156"/>
        <source>Colour Cycling</source>
        <extracomment>Milliseconds per cycling tick, derived from the tuning FPS (S12). Emitted with a list of display colours to preview (rotated palette). Emitted with ``(start, end, step)`` when Apply commits the cycle state.</extracomment>
        <translation>Farbzyklen</translation>
    </message>
    <message>
        <location filename="../ui/colour_cycling_panel.py" line="157"/>
        <source>Colour cycling panel</source>
        <translation>Bedienfeld für Farbzyklen</translation>
    </message>
    <message>
        <location filename="../ui/colour_cycling_panel.py" line="158"/>
        <source>Start</source>
        <translation>Start</translation>
    </message>
    <message>
        <location filename="../ui/colour_cycling_panel.py" line="159"/>
        <source>End</source>
        <translation>Ende</translation>
    </message>
    <message>
        <location filename="../ui/colour_cycling_panel.py" line="160"/>
        <source>Step</source>
        <translation>Schritt</translation>
    </message>
    <message>
        <location filename="../ui/colour_cycling_panel.py" line="161"/>
        <source>Cycle range start index</source>
        <translation>Startindex des Zyklusbereichs</translation>
    </message>
    <message>
        <location filename="../ui/colour_cycling_panel.py" line="162"/>
        <source>Cycle range end index</source>
        <translation>Endindex des Zyklusbereichs</translation>
    </message>
    <message>
        <location filename="../ui/colour_cycling_panel.py" line="163"/>
        <source>Cycle step</source>
        <translation>Zyklusschritt</translation>
    </message>
    <message>
        <location filename="../ui/colour_cycling_panel.py" line="164"/>
        <source>Play / Stop</source>
        <translation>Abspielen / Stopp</translation>
    </message>
    <message>
        <location filename="../ui/colour_cycling_panel.py" line="165"/>
        <source>Apply</source>
        <translation>Anwenden</translation>
    </message>
</context>
<context>
    <name>Colour_Hub_Menu</name>
    <message>
        <location filename="../ui/colour_hub_menu.py" line="642"/>
        <source>Colour Hub</source>
        <extracomment>Emitted with an RGBA tuple whenever a colour is picked (apply immediately, leg 1 — the live preview stream; never refused, REQ-P3-UI-006 clause 1). Emitted with an RGBA tuple on a COMPLETED pick only — one emission per discrete gesture (a wheel-drag release, a keyboard nudge release, a numeric spin&apos;s editingFinished, a single click on a harmony/shade/tint swatch, or a single click on a Favourites entry). A DOUBLE click / a keyboard activation on either swatch surface adopts instead and never reaches this signal (REQ-IS-UI-019/-020/-022, D-11). The shell (``ui/main_window.py``) uses this to run the active tool at the hub&apos;s anchor pixel as leg 2 (REQ-P3-UI-006 clauses 2-6). Re-emitted when the Favourites model changes (so the shell persists it). Set by the app-wide dismiss filter (below) to the ``timestamp()`` of the RightButton press that just hid this hub, and consumed once by :meth:`consume_dismiss_timestamp`. ``None`` when no dismissal is pending recognition.</extracomment>
        <translation>Farbzentrale</translation>
    </message>
    <message>
        <location filename="../ui/colour_hub_menu.py" line="643"/>
        <source>Colour hub</source>
        <translation>Farbzentrale</translation>
    </message>
    <message>
        <location filename="../ui/colour_hub_menu.py" line="644"/>
        <source>Add to Favourites</source>
        <translation>Zu Favoriten hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/colour_hub_menu.py" line="647"/>
        <source>This tool does not paint the active colour, so the colour wheel is hidden here.</source>
        <translation>Dieses Werkzeug malt nicht mit der aktiven Farbe, daher ist das Farbrad hier ausgeblendet.</translation>
    </message>
</context>
<context>
    <name>Colour_Wheel_Widget</name>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="354"/>
        <location filename="../ui/colour_wheel_widget.py" line="637"/>
        <source>Red channel</source>
        <extracomment>Emitted with the picked :class:`QColor` on any user-initiated change that ADOPTS into the wheel (wheel-pad drag, value slider, numeric entries, and a harmony/shade/tint swatch&apos;s double-click/keyboard activation — never a swatch&apos;s single click). Emitted with a harmony/shade/tint swatch&apos;s own RGBA tuple on a single left click (REQ-IS-UI-020). PAINT-only: the wheel&apos;s own selection is deliberately left unchanged, unlike :attr:`colorPicked`.</extracomment>
        <translation>Rotkanal</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="357"/>
        <location filename="../ui/colour_wheel_widget.py" line="638"/>
        <source>Green channel</source>
        <translation>Grünkanal</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="360"/>
        <location filename="../ui/colour_wheel_widget.py" line="639"/>
        <source>Blue channel</source>
        <translation>Blaukanal</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="363"/>
        <location filename="../ui/colour_wheel_widget.py" line="640"/>
        <source>Hue</source>
        <translation>Farbton</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="366"/>
        <location filename="../ui/colour_wheel_widget.py" line="641"/>
        <source>Saturation</source>
        <translation>Sättigung</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="369"/>
        <location filename="../ui/colour_wheel_widget.py" line="629"/>
        <location filename="../ui/colour_wheel_widget.py" line="642"/>
        <source>Value</source>
        <translation>Hellwert</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="564"/>
        <source>Current colour %1</source>
        <translation>Aktuelle Farbe %1</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="627"/>
        <source>Colour wheel picker</source>
        <translation>Farbradauswahl</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="630"/>
        <source>Brightness value</source>
        <translation>Hellwert</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="631"/>
        <source>R</source>
        <translation>R</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="632"/>
        <source>G</source>
        <translation>G</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="633"/>
        <source>B</source>
        <translation>B</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="634"/>
        <source>H</source>
        <translation>H</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="635"/>
        <source>S</source>
        <translation>S</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="636"/>
        <source>V</source>
        <translation>V</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="643"/>
        <source>Hex colour</source>
        <translation>Hex-Farbe</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="644"/>
        <source>Complementary</source>
        <translation>Komplementär</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="645"/>
        <source>Analogous</source>
        <translation>Analog</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="646"/>
        <source>Triadic</source>
        <translation>Triadisch</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="647"/>
        <source>Tetradic</source>
        <translation>Tetradisch</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="648"/>
        <source>Split-complementary</source>
        <translation>Split-Komplementär</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="649"/>
        <source>Shades</source>
        <translation>Schattierungen</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="650"/>
        <source>Tints</source>
        <translation>Tönungen</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="661"/>
        <source>harmony</source>
        <translation>Harmonie</translation>
    </message>
</context>
<context>
    <name>Comments_Panel</name>
    <message>
        <location filename="../ui/comments_panel.py" line="117"/>
        <location filename="../ui/comments_panel.py" line="125"/>
        <location filename="../ui/comments_panel.py" line="135"/>
        <location filename="../ui/comments_panel.py" line="147"/>
        <location filename="../ui/comments_panel.py" line="169"/>
        <location filename="../ui/comments_panel.py" line="233"/>
        <source>Comments</source>
        <translation>Kommentare</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="118"/>
        <source>Open a shared project before commenting.</source>
        <translation>Öffnen Sie ein geteiltes Projekt, bevor Sie kommentieren.</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="126"/>
        <source>Enter your member id before commenting.</source>
        <translation>Geben Sie Ihre Mitglieds-ID ein, bevor Sie kommentieren.</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/comments_panel.py" line="136"/>
        <source>A comment may be at most %n bytes.</source>
        <translation>
            <numerusform>Ein Kommentar darf höchstens %n Byte lang sein.</numerusform>
            <numerusform>Ein Kommentar darf höchstens %n Bytes lang sein.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="207"/>
        <source>Resolved</source>
        <translation>Erledigt</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="207"/>
        <source>Open</source>
        <translation>Offen</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/comments_panel.py" line="222"/>
        <source>%1 / %n bytes</source>
        <translation>
            <numerusform>%1 / %n Byte</numerusform>
            <numerusform>%1 / %n Bytes</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="234"/>
        <source>Your member id:</source>
        <translation>Ihre Mitglieds-ID:</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="235"/>
        <source>e.g. alice</source>
        <translation>z.&#xa0;B. alice</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="236"/>
        <source>Comment author id</source>
        <translation>Autoren-ID des Kommentars</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="238"/>
        <source>Author</source>
        <translation>Autor</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="238"/>
        <source>Comment</source>
        <translation>Kommentar</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="238"/>
        <source>Status</source>
        <translation>Status</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="240"/>
        <source>Comment thread</source>
        <translation>Kommentarverlauf</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="241"/>
        <source>Write a comment…</source>
        <translation>Kommentar schreiben…</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="242"/>
        <source>New comment text</source>
        <translation>Text des neuen Kommentars</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="243"/>
        <source>Reply to selected</source>
        <translation>Auf Auswahl antworten</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="244"/>
        <source>Reply to the selected comment</source>
        <translation>Auf den ausgewählten Kommentar antworten</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="245"/>
        <source>Add Comment</source>
        <translation>Kommentar hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="246"/>
        <source>Add the comment</source>
        <translation>Kommentar hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="247"/>
        <source>Resolve</source>
        <translation>Erledigen</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="248"/>
        <source>Resolve the selected comment</source>
        <translation>Ausgewählten Kommentar als erledigt markieren</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="249"/>
        <source>Comment byte count</source>
        <translation>Bytezahl des Kommentars</translation>
    </message>
</context>
<context>
    <name>Cursor_Feedback_Overlay</name>
    <message>
        <location filename="../ui/cursor_feedback_overlay.py" line="103"/>
        <location filename="../ui/cursor_feedback_overlay.py" line="160"/>
        <source>Cursor feedback</source>
        <extracomment>Progress fraction (0..1 of FEEDBACK_DURATION_MS) at which the fall to zero begins.</extracomment>
        <translation>Cursor-Rückmeldung</translation>
    </message>
</context>
<context>
    <name>Dependency_Graph_View</name>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="169"/>
        <source>Dependency cycle detected (graph unchanged): %1</source>
        <extracomment>Item roles: whether a row is a broken edge, and the edge it stands for. The asset in scope (``&quot;&quot;`` = the whole catalog). The kind of the last cycle failure at :meth:`show_edges` (``None`` = none).</extracomment>
        <translation>Abhängigkeitszyklus erkannt (Diagramm unverändert): %1</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="202"/>
        <source>Dependencies (depends on)</source>
        <translation>Abhängigkeiten (hängt ab von)</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="208"/>
        <source>Dependents (referenced by)</source>
        <translation>Abhängige Assets (referenziert von)</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="238"/>
        <source>Broken (%1)</source>
        <translation>Defekt (%1)</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="262"/>
        <source>%1 (%2)</source>
        <translation>%1 (%2)</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="270"/>
        <source>Sprite</source>
        <translation>Sprite</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="271"/>
        <source>Animation</source>
        <translation>Animation</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="272"/>
        <source>Tileset</source>
        <translation>Tileset</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="273"/>
        <source>Tilemap</source>
        <translation>Tilemap</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="274"/>
        <source>Palette</source>
        <translation>Palette</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="281"/>
        <source>missing target</source>
        <translation>fehlendes Ziel</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="283"/>
        <source>changed target</source>
        <translation>geändertes Ziel</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="290"/>
        <source>No broken references</source>
        <translation>Keine defekten Referenzen</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="293"/>
        <source>Broken references: %1</source>
        <translation>Defekte Referenzen: %1</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="295"/>
        <source>Broken reference summary</source>
        <translation>Zusammenfassung der defekten Referenzen</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="299"/>
        <source>Dependency graph</source>
        <translation>Abhängigkeitsdiagramm</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="300"/>
        <source>Asset</source>
        <translation>Asset</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="300"/>
        <source>Status</source>
        <translation>Status</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="301"/>
        <source>Dependency relations</source>
        <translation>Abhängigkeitsbeziehungen</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="302"/>
        <source>Dependency cycle notice</source>
        <translation>Hinweis auf Abhängigkeitszyklus</translation>
    </message>
</context>
<context>
    <name>Document_Transform_Confirm_Dialog</name>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="92"/>
        <source>Confirm Large Transform</source>
        <translation>Große Transformation bestätigen</translation>
    </message>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="93"/>
        <source>Confirm large document transform dialog</source>
        <translation>Dialog zur Bestätigung einer großen Dokumenttransformation</translation>
    </message>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="99"/>
        <source>%1 will resample every layer and mask of this document to %2 × %3 px, using up to %4 of memory at once. Proceed?</source>
        <translation>Der Vorgang „%1“ berechnet alle Ebenen und Masken dieses Dokuments neu auf %2 × %3 px und belegt dabei bis zu %4 Arbeitsspeicher gleichzeitig. Fortfahren?</translation>
    </message>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="107"/>
        <source>Transform cost summary</source>
        <translation>Zusammenfassung der Transformationskosten</translation>
    </message>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="108"/>
        <source>Proceed</source>
        <translation>Fortfahren</translation>
    </message>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="109"/>
        <source>Proceed with the transform</source>
        <translation>Mit der Transformation fortfahren</translation>
    </message>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="110"/>
        <source>Cancel</source>
        <translation>Abbrechen</translation>
    </message>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="111"/>
        <source>Cancel the transform</source>
        <translation>Transformation abbrechen</translation>
    </message>
</context>
<context>
    <name>Document_Transform_Progress_Dialog</name>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="197"/>
        <source>Transforming Document</source>
        <extracomment>Emitted when the user asks to stop — via the button, Escape, or the window&apos;s close control. The caller (the runner) decides what &quot;stop&quot; means; this dialog only reports the request.</extracomment>
        <translation>Dokument wird transformiert</translation>
    </message>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="198"/>
        <source>Document transform progress dialog</source>
        <translation>Dialog zum Fortschritt der Dokumenttransformation</translation>
    </message>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="199"/>
        <source>%1…</source>
        <translation>%1…</translation>
    </message>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="200"/>
        <source>Transform operation in progress</source>
        <translation>Transformation läuft</translation>
    </message>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="201"/>
        <source>Transform progress</source>
        <translation>Transformationsfortschritt</translation>
    </message>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="202"/>
        <source>Cancel</source>
        <translation>Abbrechen</translation>
    </message>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="203"/>
        <source>Cancel the transform</source>
        <translation>Transformation abbrechen</translation>
    </message>
</context>
<context>
    <name>Document_View</name>
    <message>
        <location filename="../ui/multi_view.py" line="119"/>
        <source>Document view {0}</source>
        <extracomment>Per-wheel-notch zoom step for an extra view (independent of the primary view). Emitted with the picked RGBA tuple when a plain wheel notch travels the shared Favourites cursor (REQ-IS-UI-008, D-16 — this surface is a navigate-only view of the SAME live document scene as the primary Canvas_View, so the active colour it sets is real document context). The persisted Favourites model bound via :meth:`set_favourites_model`; ``None`` until the shell binds one.</extracomment>
        <translation>Dokumentansicht {0}</translation>
    </message>
    <message>
        <location filename="../ui/multi_view.py" line="123"/>
        <source>An extra synced view of the same document (independent zoom/pan)</source>
        <translation>Eine zusätzliche synchronisierte Ansicht desselben Dokuments (eigener Zoom, eigene Verschiebung)</translation>
    </message>
</context>
<context>
    <name>Export_Dialog</name>
    <message>
        <location filename="../ui/export_dialog.py" line="265"/>
        <source>%1 → %2</source>
        <extracomment>Presentation-only spin bounds (UI clamps; the logic layer re-validates, S12).</extracomment>
        <translation>%1 → %2</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="293"/>
        <source>Whole document</source>
        <translation>Gesamtes Dokument</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="301"/>
        <source>Animated GIF (*.gif)</source>
        <translation>Animiertes GIF (*.gif)</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="303"/>
        <source>PNG image (*.png)</source>
        <translation>PNG-Bild (*.png)</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="305"/>
        <source>Export To</source>
        <translation>Exportieren nach</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="313"/>
        <source>Export</source>
        <translation>Exportieren</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="314"/>
        <source>Format</source>
        <translation>Format</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="315"/>
        <location filename="../ui/export_dialog.py" line="343"/>
        <source>Engine preset</source>
        <translation>Engine-Voreinstellung</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="316"/>
        <source>Destination</source>
        <translation>Ziel</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="317"/>
        <source>Browse…</source>
        <translation>Durchsuchen…</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="318"/>
        <source>Also add to the asset library</source>
        <translation>Auch zur Asset-Bibliothek hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="320"/>
        <source>PNG image</source>
        <translation>PNG-Bild</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="321"/>
        <source>Animated GIF</source>
        <translation>Animiertes GIF</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="322"/>
        <source>Sprite sheet</source>
        <translation>Sprite Sheet</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="323"/>
        <source>Texture atlas</source>
        <translation>Texturatlas</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="324"/>
        <source>None</source>
        <translation>Keine</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="325"/>
        <source>Unity</source>
        <translation>Unity</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="326"/>
        <source>Godot</source>
        <translation>Godot</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="329"/>
        <source>Exports the first frame as a flattened PNG image.</source>
        <translation>Exportiert den ersten Frame als auf eine Ebene reduziertes PNG-Bild.</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="331"/>
        <source>Frames</source>
        <translation>Frames</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="332"/>
        <source>Loop count</source>
        <translation>Anzahl der Wiederholungen</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="333"/>
        <source>Loop count (0 = loop forever).</source>
        <translation>Anzahl der Wiederholungen (0 = endlos wiederholen).</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="334"/>
        <source>Columns</source>
        <translation>Spalten</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="335"/>
        <location filename="../ui/export_dialog.py" line="337"/>
        <source>Padding (px)</source>
        <translation>Abstand (px)</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="336"/>
        <location filename="../ui/export_dialog.py" line="339"/>
        <source>Write JSON metadata</source>
        <translation>JSON-Metadaten schreiben</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="338"/>
        <source>Max dimension (px)</source>
        <translation>Maximale Größe (px)</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="342"/>
        <source>Export format</source>
        <translation>Exportformat</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="344"/>
        <source>Destination path</source>
        <translation>Zielpfad</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="345"/>
        <source>Browse for destination</source>
        <translation>Ziel durchsuchen</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="347"/>
        <source>Also add this export to the asset library</source>
        <translation>Diesen Export auch zur Asset-Bibliothek hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="349"/>
        <source>GIF frame source</source>
        <translation>Frame-Quelle für GIF</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="350"/>
        <source>GIF loop count</source>
        <translation>Wiederholungen des GIF</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="351"/>
        <source>Sprite-sheet columns</source>
        <translation>Spalten des Sprite Sheets</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="352"/>
        <source>Sprite-sheet padding</source>
        <translation>Abstand im Sprite Sheet</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="353"/>
        <source>Write sprite-sheet JSON</source>
        <translation>JSON für das Sprite Sheet schreiben</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="354"/>
        <source>Atlas padding</source>
        <translation>Abstand im Atlas</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="355"/>
        <source>Atlas max dimension</source>
        <translation>Maximale Atlasgröße</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="356"/>
        <source>Write atlas JSON</source>
        <translation>Atlas-JSON schreiben</translation>
    </message>
</context>
<context>
    <name>Extract_Palette_Dialog</name>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="130"/>
        <source>Choose Image</source>
        <extracomment>Extraction method tokens carried in the method combo&apos;s item data.</extracomment>
        <translation>Bild auswählen</translation>
    </message>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="132"/>
        <source>Images (*.png *.jpg *.jpeg *.bmp *.gif)</source>
        <translation>Bilder (*.png *.jpg *.jpeg *.bmp *.gif)</translation>
    </message>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="139"/>
        <location filename="../ui/extract_palette_dialog.py" line="158"/>
        <source>Extract Palette</source>
        <translation>Palette extrahieren</translation>
    </message>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="139"/>
        <source>Could not load the image.</source>
        <translation>Das Bild konnte nicht geladen werden.</translation>
    </message>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="169"/>
        <source>Extract Palette from Image</source>
        <translation>Palette aus Bild extrahieren</translation>
    </message>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="170"/>
        <source>Extract palette dialog</source>
        <translation>Dialog zum Extrahieren der Palette</translation>
    </message>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="171"/>
        <source>Choose Image…</source>
        <translation>Bild auswählen…</translation>
    </message>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="172"/>
        <source>No image chosen</source>
        <translation>Kein Bild ausgewählt</translation>
    </message>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="173"/>
        <source>Colours (N)</source>
        <translation>Farben (N)</translation>
    </message>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="174"/>
        <source>Method</source>
        <translation>Methode</translation>
    </message>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="175"/>
        <source>Number of colours</source>
        <translation>Anzahl der Farben</translation>
    </message>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="176"/>
        <source>Extraction method</source>
        <translation>Extraktionsmethode</translation>
    </message>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="177"/>
        <source>Median cut (fast)</source>
        <translation>Median-Cut (schnell)</translation>
    </message>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="178"/>
        <source>K-means (higher quality)</source>
        <translation>K-Means (höhere Qualität)</translation>
    </message>
</context>
<context>
    <name>Failure_Messages</name>
    <message>
        <location filename="../ui/failure_messages.py" line="151"/>
        <source>The operation timed out.</source>
        <extracomment>The most links of a chain read; a longer chain is read only this far.</extracomment>
        <translation>Das Zeitlimit für den Vorgang wurde überschritten.</translation>
    </message>
    <message>
        <location filename="../ui/failure_messages.py" line="155"/>
        <source>The connection failed.</source>
        <translation>Die Verbindung ist fehlgeschlagen.</translation>
    </message>
    <message>
        <location filename="../ui/failure_messages.py" line="157"/>
        <source>The file or folder could not be found.</source>
        <translation>Die Datei oder der Ordner konnte nicht gefunden werden.</translation>
    </message>
    <message>
        <location filename="../ui/failure_messages.py" line="161"/>
        <source>Access to the file or folder was denied.</source>
        <translation>Der Zugriff auf die Datei oder den Ordner wurde verweigert.</translation>
    </message>
    <message>
        <location filename="../ui/failure_messages.py" line="165"/>
        <source>A value was not valid for this operation.</source>
        <translation>Ein Wert war für diesen Vorgang ungültig.</translation>
    </message>
    <message>
        <location filename="../ui/failure_messages.py" line="168"/>
        <source>The operation could not be completed.</source>
        <translation>Der Vorgang konnte nicht abgeschlossen werden.</translation>
    </message>
</context>
<context>
    <name>Favourites_Panel</name>
    <message>
        <location filename="../ui/colour_hub_menu.py" line="279"/>
        <source>Favourites</source>
        <extracomment>Edge of a Favourites swatch icon, px (presentation-only sizing). Keys that nudge the wheel pad&apos;s hue/saturation (``_WheelPad.keyPressEvent``); a KeyRelease for one of these is a discrete, already-completed pick (REQ-P3- UI-006 leg 2), unlike Tab/other keys the pad never acts on. Single left click on a favourite — paint that colour, leave the wheel alone. Double left click / Enter / Return on a favourite — adopt that colour into the wheel, paint nothing. Deprecated alias of :attr:`favouriteActivated`, kept for pre-2026-08-31 callers of the pre-split single ``favouriteChosen`` signal. Emitted alongside :attr:`favouriteActivated` ONLY — never alongside :attr:`favouritePicked`, so it never resurrects the fused-gesture defect this split fixes (REQ-IS-UI-019). New code should connect :attr:`favouritePicked` / :attr:`favouriteActivated` directly. Emitted whenever the underlying model is mutated (so the shell persists it).</extracomment>
        <translation>Favoriten</translation>
    </message>
    <message>
        <location filename="../ui/colour_hub_menu.py" line="280"/>
        <source>Favourites panel</source>
        <translation>Favoritenbedienfeld</translation>
    </message>
    <message>
        <location filename="../ui/colour_hub_menu.py" line="281"/>
        <source>Favourite colours</source>
        <translation>Favorisierte Farben</translation>
    </message>
    <message>
        <location filename="../ui/colour_hub_menu.py" line="282"/>
        <source>Remove</source>
        <translation>Entfernen</translation>
    </message>
    <message>
        <location filename="../ui/colour_hub_menu.py" line="283"/>
        <source>Move Up</source>
        <translation>Nach oben</translation>
    </message>
    <message>
        <location filename="../ui/colour_hub_menu.py" line="284"/>
        <source>Move Down</source>
        <translation>Nach unten</translation>
    </message>
</context>
<context>
    <name>Frame_Tags_Panel</name>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="266"/>
        <source>%1  [%2–%3]  %4</source>
        <extracomment>Emitted with the :class:`FrameTag` to play as a named animation (UI-014).</extracomment>
        <translation>%1  [%2–%3]  %4</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="267"/>
        <source>(unnamed)</source>
        <translation>(unbenannt)</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="317"/>
        <location filename="../ui/frame_tags_panel.py" line="323"/>
        <location filename="../ui/frame_tags_panel.py" line="394"/>
        <source>Add Tag</source>
        <translation>Tag hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="346"/>
        <location filename="../ui/frame_tags_panel.py" line="352"/>
        <location filename="../ui/frame_tags_panel.py" line="395"/>
        <source>Edit Tag</source>
        <translation>Tag bearbeiten</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="363"/>
        <location filename="../ui/frame_tags_panel.py" line="396"/>
        <source>Remove Tag</source>
        <translation>Tag entfernen</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="388"/>
        <source>Frame tags panel</source>
        <translation>Bedienfeld für Frame-Tags</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="389"/>
        <source>Tag actions</source>
        <translation>Tag-Aktionen</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="390"/>
        <source>Frame tags</source>
        <translation>Frame-Tags</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="392"/>
        <source>Named animations; double-click to edit</source>
        <translation>Benannte Animationen; zum Bearbeiten doppelklicken</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="397"/>
        <source>Play Tag</source>
        <translation>Tag abspielen</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="399"/>
        <source>Play the selected tag as its own animation</source>
        <translation>Das ausgewählte Tag als eigene Animation abspielen</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="401"/>
        <source>Play tag</source>
        <translation>Tag abspielen</translation>
    </message>
</context>
<context>
    <name>Guide_Logo_Switch_Widget</name>
    <message>
        <location filename="../ui/guide_logo_switch.py" line="121"/>
        <source>Switch the pixel font for the guide&apos;s pages</source>
        <extracomment>Accessible name of the switch; screen readers announce it.</extracomment>
        <translation>Pixelschrift für die Seiten des Handbuchs umschalten</translation>
    </message>
</context>
<context>
    <name>Integrity_Notices</name>
    <message>
        <location filename="../ui/integrity_notices.py" line="55"/>
        <source>Last Layer in Frame</source>
        <translation>Letzte Ebene im Frame</translation>
    </message>
    <message>
        <location filename="../ui/integrity_notices.py" line="56"/>
        <source>Every frame needs at least one layer that is not a group, so this change was not made.</source>
        <translation>Jeder Frame benötigt mindestens eine Ebene, die keine Gruppe ist, daher wurde diese Änderung nicht vorgenommen.</translation>
    </message>
    <message>
        <location filename="../ui/integrity_notices.py" line="77"/>
        <source>The project could not be opened again in its current state, so it was not saved.</source>
        <translation>Das Projekt ließe sich in seinem aktuellen Zustand nicht erneut öffnen, daher wurde es nicht gespeichert.</translation>
    </message>
    <message>
        <location filename="../ui/integrity_notices.py" line="85"/>
        <source>Could not save %1:
%2</source>
        <translation>Speichern von %1 nicht möglich:
%2</translation>
    </message>
    <message>
        <location filename="../ui/integrity_notices.py" line="91"/>
        <source>Save Failed</source>
        <translation>Speichern fehlgeschlagen</translation>
    </message>
    <message>
        <location filename="../ui/integrity_notices.py" line="110"/>
        <source>Replace File?</source>
        <translation>Datei ersetzen?</translation>
    </message>
    <message>
        <location filename="../ui/integrity_notices.py" line="112"/>
        <source>The project will be saved as %1, which already exists. Do you want to replace it?</source>
        <translation>Das Projekt wird als %1 gespeichert. Diese Datei ist bereits vorhanden. Möchten Sie sie ersetzen?</translation>
    </message>
    <message>
        <location filename="../ui/integrity_notices.py" line="119"/>
        <source>Replace</source>
        <translation>Ersetzen</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/integrity_notices.py" line="145"/>
        <source>The masks of these %n groups did not match the canvas size and were removed:
%1</source>
        <translation>
            <numerusform>Die Maske dieser Gruppe passte nicht zur Arbeitsflächengröße und wurde entfernt:
%1</numerusform>
            <numerusform>Die Masken dieser %n Gruppen passten nicht zur Arbeitsflächengröße und wurden entfernt:
%1</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/integrity_notices.py" line="166"/>
        <source>Group Mask Removed</source>
        <translation>Gruppenmaske entfernt</translation>
    </message>
    <message>
        <location filename="../ui/integrity_notices.py" line="182"/>
        <source>The map has %1 tile layers, more than the limit of %2.</source>
        <translation>Die Map hat %1 Tile-Ebenen, mehr als die Höchstzahl von %2.</translation>
    </message>
    <message>
        <location filename="../ui/integrity_notices.py" line="198"/>
        <source>%1 had been renamed, moved or deleted, so the project was saved again in the same folder.</source>
        <translation>%1 war umbenannt, verschoben oder gelöscht worden, daher wurde das Projekt erneut im selben Ordner gespeichert.</translation>
    </message>
    <message>
        <location filename="../ui/integrity_notices.py" line="205"/>
        <source>File Saved Again</source>
        <translation>Datei erneut gespeichert</translation>
    </message>
</context>
<context>
    <name>Iso_Grid_Dialog</name>
    <message>
        <location filename="../ui/iso_grid_dialog.py" line="122"/>
        <source>Configure Isometric Grid</source>
        <extracomment>Sane bounds for the ``W:H`` tile ratio field (2:1 dimetric default is 2.0; true-iso is ~1.732). Not a lattice geometry decision — just a widget bound keeping the field away from non-finite/degenerate input before it ever reaches ``IsoGridConfig`` validation (S12).</extracomment>
        <translation>Isometrisches Raster konfigurieren</translation>
    </message>
    <message>
        <location filename="../ui/iso_grid_dialog.py" line="123"/>
        <source>Tile width</source>
        <translation>Tile-Breite</translation>
    </message>
    <message>
        <location filename="../ui/iso_grid_dialog.py" line="124"/>
        <source>Tile ratio (W:H)</source>
        <translation>Tile-Verhältnis (B:H)</translation>
    </message>
    <message>
        <location filename="../ui/iso_grid_dialog.py" line="125"/>
        <source>Origin X</source>
        <translation>Ursprung X</translation>
    </message>
    <message>
        <location filename="../ui/iso_grid_dialog.py" line="126"/>
        <source>Origin Y</source>
        <translation>Ursprung Y</translation>
    </message>
    <message>
        <location filename="../ui/iso_grid_dialog.py" line="127"/>
        <source>Isometric tile width</source>
        <translation>Breite der isometrischen Tiles</translation>
    </message>
    <message>
        <location filename="../ui/iso_grid_dialog.py" line="128"/>
        <source>Isometric tile ratio</source>
        <translation>Verhältnis der isometrischen Tiles</translation>
    </message>
    <message>
        <location filename="../ui/iso_grid_dialog.py" line="129"/>
        <source>Isometric grid origin X</source>
        <translation>Ursprung X des isometrischen Rasters</translation>
    </message>
    <message>
        <location filename="../ui/iso_grid_dialog.py" line="130"/>
        <source>Isometric grid origin Y</source>
        <translation>Ursprung Y des isometrischen Rasters</translation>
    </message>
    <message>
        <location filename="../ui/iso_grid_dialog.py" line="133"/>
        <source>OK</source>
        <translation>OK</translation>
    </message>
    <message>
        <location filename="../ui/iso_grid_dialog.py" line="136"/>
        <source>Cancel</source>
        <translation>Abbrechen</translation>
    </message>
</context>
<context>
    <name>Layer_Panel</name>
    <message>
        <location filename="../ui/layer_panel.py" line="446"/>
        <source>Normal</source>
        <extracomment>Emitted with the selected node (``Layer`` / ``LayerGroup`` / ``None``). Emitted ``(enabled, node)`` when the mask-edit target changes: the toggle flips or another node is selected (route paint to that node&apos;s mask). Emitted when a mask attach/remove/edit is refused because the target node is locked (D-05); the shell surfaces a &quot;layer is locked&quot; notice.</extracomment>
        <translation>Normal</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="447"/>
        <source>Multiply</source>
        <translation>Multiplizieren</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="448"/>
        <source>Screen</source>
        <translation>Bildschirm</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="449"/>
        <source>Overlay</source>
        <translation>Overlay</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="450"/>
        <source>Darken</source>
        <translation>Abdunkeln</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="451"/>
        <source>Lighten</source>
        <translation>Aufhellen</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="452"/>
        <source>Colour Dodge</source>
        <translation>Farbig abwedeln</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="453"/>
        <source>Colour Burn</source>
        <translation>Farbig nachbelichten</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="454"/>
        <source>Hard Light</source>
        <translation>Hartes Licht</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="455"/>
        <source>Soft Light</source>
        <translation>Weiches Licht</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="456"/>
        <source>Difference</source>
        <translation>Differenz</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="457"/>
        <source>Exclusion</source>
        <translation>Ausschluss</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="656"/>
        <source>Layer</source>
        <translation>Ebene</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="660"/>
        <location filename="../ui/layer_panel.py" line="892"/>
        <source>Add Layer</source>
        <translation>Ebene hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="676"/>
        <location filename="../ui/layer_panel.py" line="893"/>
        <source>Remove Layer</source>
        <translation>Ebene entfernen</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="689"/>
        <location filename="../ui/layer_panel.py" line="894"/>
        <source>Duplicate Layer</source>
        <translation>Ebene duplizieren</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="698"/>
        <location filename="../ui/layer_panel.py" line="895"/>
        <source>Group</source>
        <translation>Gruppe</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="702"/>
        <source>Group Layers</source>
        <translation>Ebenen gruppieren</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="714"/>
        <source>Ungroup Layers</source>
        <translation>Ebenengruppierung aufheben</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="735"/>
        <location filename="../ui/layer_panel.py" line="880"/>
        <location filename="../ui/layer_panel.py" line="900"/>
        <source>Add Mask</source>
        <translation>Maske hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="742"/>
        <location filename="../ui/layer_panel.py" line="880"/>
        <source>Remove Mask</source>
        <translation>Maske entfernen</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="766"/>
        <source>Toggle Reference</source>
        <translation>Referenz umschalten</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="776"/>
        <source>Smart</source>
        <translation>Smart</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="780"/>
        <source>Create Smart Layer</source>
        <translation>Smart-Ebene erstellen</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="837"/>
        <source>Move Layer</source>
        <translation>Ebene verschieben</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="886"/>
        <source>Layers panel</source>
        <translation>Ebenenbedienfeld</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="887"/>
        <source>Layer actions</source>
        <translation>Ebenenaktionen</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="888"/>
        <source>Layer tree</source>
        <translation>Ebenenstruktur</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="890"/>
        <source>Layers top-to-bottom; drag to reorder or re-parent</source>
        <translation>Ebenen von oben nach unten; zum Umordnen oder zum Verschieben in eine andere Gruppe ziehen</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="896"/>
        <source>Ungroup</source>
        <translation>Gruppierung aufheben</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="897"/>
        <source>Edit Mask</source>
        <translation>Maske bearbeiten</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="898"/>
        <source>Reference</source>
        <translation>Referenz</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="899"/>
        <source>Smart Layer</source>
        <translation>Smart-Ebene</translation>
    </message>
</context>
<context>
    <name>Macro_Controls</name>
    <message>
        <location filename="../ui/macro_controls.py" line="145"/>
        <source>Running…</source>
        <extracomment>``(Macro, label)`` — the host should replay this macro on the active document (as one undoable grouped command, REQ-P8-UI-002). ``(recording,)`` — recording started / stopped (view state, not undoable). The user asked to cancel the in-flight automation run (C-07); the host relays this to ``Automation_Controller.cancel()``.</extracomment>
        <translation>Wird ausgeführt…</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="147"/>
        <source>Done</source>
        <translation>Fertig</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="148"/>
        <source>Idle</source>
        <translation>Inaktiv</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="193"/>
        <source>Macro Error</source>
        <translation>Makrofehler</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/macro_controls.py" line="201"/>
        <source>Recording %1 (%n steps)</source>
        <translation>
            <numerusform>Aufnahme von %1 (%n Schritt)</numerusform>
            <numerusform>Aufnahme von %1 (%n Schritte)</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="223"/>
        <source>Macro</source>
        <translation>Makro</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="241"/>
        <source>Save Macro</source>
        <translation>Makro speichern</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="243"/>
        <location filename="../ui/macro_controls.py" line="269"/>
        <source>Macro files (*%1)</source>
        <translation>Makrodateien (*%1)</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="252"/>
        <source>Save Macro Failed</source>
        <translation>Speichern des Makros fehlgeschlagen</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="267"/>
        <source>Load Macro</source>
        <translation>Makro laden</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="278"/>
        <source>Load Macro Failed</source>
        <translation>Laden des Makros fehlgeschlagen</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/macro_controls.py" line="313"/>
        <source>Recording… %n steps captured</source>
        <translation>
            <numerusform>Aufnahme läuft… %n Schritt erfasst</numerusform>
            <numerusform>Aufnahme läuft… %n Schritte erfasst</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="316"/>
        <source>Not recording</source>
        <translation>Keine Aufnahme</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="320"/>
        <source>Stop Recording</source>
        <translation>Aufnahme beenden</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="320"/>
        <source>Record Macro</source>
        <translation>Makro aufnehmen</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="322"/>
        <source>Replay</source>
        <translation>Abspielen</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="323"/>
        <source>Save…</source>
        <translation>Speichern…</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="324"/>
        <source>Load…</source>
        <translation>Laden…</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="325"/>
        <source>Remove</source>
        <translation>Entfernen</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="326"/>
        <source>Cancel</source>
        <translation>Abbrechen</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="327"/>
        <source>Macro controls</source>
        <translation>Makrosteuerung</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="328"/>
        <source>Record or stop a macro</source>
        <translation>Makro aufnehmen oder Aufnahme beenden</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="329"/>
        <source>Macro recording status</source>
        <translation>Status der Makroaufnahme</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="330"/>
        <source>Recorded and loaded macros</source>
        <translation>Aufgenommene und geladene Makros</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="331"/>
        <source>Replay the selected macro</source>
        <translation>Ausgewähltes Makro abspielen</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="332"/>
        <source>Save the selected macro</source>
        <translation>Ausgewähltes Makro speichern</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="333"/>
        <source>Load a macro from a file</source>
        <translation>Makro aus einer Datei laden</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="334"/>
        <source>Remove the selected macro</source>
        <translation>Ausgewähltes Makro entfernen</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="335"/>
        <source>Cancel the running automation</source>
        <translation>Laufende Automatisierung abbrechen</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="337"/>
        <source>Stops the in-flight automation run; enabled only while busy.</source>
        <translation>Bricht den laufenden Automatisierungsvorgang ab; nur während der Ausführung verfügbar.</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="339"/>
        <source>Progress</source>
        <translation>Fortschritt</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="340"/>
        <source>Macro replay progress</source>
        <translation>Fortschritt der Makrowiedergabe</translation>
    </message>
</context>
<context>
    <name>Main_Window</name>
    <message>
        <location filename="../ui/main_window.py" line="1455"/>
        <location filename="../ui/main_window.py" line="6234"/>
        <source>&amp;Undo</source>
        <extracomment>Emitted when &quot;Use system font&quot; changes (stored here; the font itself is switched by the listener that owns it). Emitted when &quot;Pixel-perfect interface&quot; changes (stored here; it takes effect at the next launch). Live mirror-centre override from the Symmetry_Panel (D-28/CF-93); ``None`` keeps the shipped canvas-centre default. The list the bundle import in progress fills with the groups whose mask it left out; read only when that import succeeds. The DSL ops of the in-flight automation run (recorded into a macro on success if recording is active); ``None`` for a macro replay (a replay is not itself re-recorded). True while an in-session timelapse playback holds the active tab&apos;s canvas + the shared undo/redo actions read-only (REQ-P9-UI-016); see ``_on_timelapse_playback_lock_changed``. The cloud project id last saved to / opened from (drives version browse). D-13: the most recently fetched remote version list (cached from the last &quot;open_list&quot;/&quot;versions&quot;/&quot;save&quot; result) — feeds the read-only ``compute_sync_state`` for the Cloud menu status line and the version browser, without a network round trip on every tab switch. D-13: the version id of a restore/recover in flight, consumed once the reconstructed document lands in its new tab (see ``_on_cloud_succeeded``). The list the restore/recover job in flight fills with the groups whose mask it left out; a new one per operation, read only on its success. Live-cursor overlays are per-tab (attached in _create_tab_aids); toggled on connect. The local member id broadcast with presence (never a token).</extracomment>
        <translation>Rückgängig</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="1457"/>
        <location filename="../ui/main_window.py" line="6235"/>
        <source>&amp;Redo</source>
        <translation>Wiederholen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="2394"/>
        <source>Untitled</source>
        <translation>Unbenannt</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3084"/>
        <source>Add Frame</source>
        <translation>Frame hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3453"/>
        <source>Unsaved Changes</source>
        <translation>Nicht gespeicherte Änderungen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3456"/>
        <source>The current document has unsaved changes. Save it before opening the dropped project?</source>
        <translation>Das aktuelle Dokument enthält nicht gespeicherte Änderungen. Möchten Sie es speichern, bevor das abgelegte Projekt geöffnet wird?</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3461"/>
        <source>Save</source>
        <translation>Speichern</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3463"/>
        <source>Discard</source>
        <translation>Verwerfen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3465"/>
        <source>Cancel</source>
        <translation>Abbrechen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3498"/>
        <source>Load Palette</source>
        <translation>Palette laden</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="2651"/>
        <source>Save Project</source>
        <translation>Projekt speichern</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="2653"/>
        <location filename="../ui/main_window.py" line="4608"/>
        <source>Pixel projects (*%1)</source>
        <translation>Pixelprojekte (*%1)</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3526"/>
        <source>Unsupported file type: %1</source>
        <translation>Nicht unterstützter Dateityp: %1</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3537"/>
        <source>Layer is locked.</source>
        <translation>Die Ebene ist gesperrt.</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3570"/>
        <source>This is the last remaining frame; a document must keep at least one.</source>
        <translation>Dies ist der letzte verbleibende Frame; ein Dokument muss mindestens einen enthalten.</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3583"/>
        <source>Click was outside the document.</source>
        <translation>Der Klick lag außerhalb des Dokuments.</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3596"/>
        <source>This layer cannot be edited directly.</source>
        <translation>Diese Ebene kann nicht direkt bearbeitet werden.</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3609"/>
        <source>No change: the colour already matched.</source>
        <translation>Keine Änderung: Die Farbe stimmte bereits überein.</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3622"/>
        <source>No tileset bound to this tilemap yet.</source>
        <translation>Dieser Tilemap ist noch kein Tileset zugeordnet.</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3634"/>
        <source>Select a tile first.</source>
        <translation>Wählen Sie zuerst ein Tile aus.</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3641"/>
        <source>Open a document before loading a palette.</source>
        <translation>Öffnen Sie ein Dokument, bevor Sie eine Palette laden.</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3649"/>
        <source>Import Failed</source>
        <translation>Import fehlgeschlagen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3650"/>
        <source>Could not import %1:
%2</source>
        <translation>Import von %1 nicht möglich:
%2</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3668"/>
        <source>Open Failed</source>
        <translation>Öffnen fehlgeschlagen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3669"/>
        <source>Could not open %1:
%2</source>
        <translation>Öffnen von %1 nicht möglich:
%2</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3793"/>
        <source>Copying selection — release, Enter to commit, Esc to cancel</source>
        <extracomment>Incoming tool ids that discard the active selection on entry (REQ-IS-UI-029). Re-activating an already-active selection tool is included deliberately, so it doubles as a start-fresh gesture — an assumption, flagged and cheap to reverse. Every other incoming tool leaves the selection untouched, so mask-constrained drawing (REQ-P2-LOGIC-006) survives a tool switch.</extracomment>
        <translation>Auswahl wird kopiert – loslassen, mit Enter übernehmen, mit Esc abbrechen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3798"/>
        <source>Moving selection — hold Ctrl to copy; Enter to commit, Esc to cancel</source>
        <translation>Auswahl wird verschoben – zum Kopieren Ctrl gedrückt halten; mit Enter übernehmen, mit Esc abbrechen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3909"/>
        <source>Add Shade Ramp</source>
        <translation>Schattierungsverlauf hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3929"/>
        <location filename="../ui/main_window.py" line="3939"/>
        <source>Constrain to Palette</source>
        <translation>Auf Palette beschränken</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3960"/>
        <location filename="../ui/main_window.py" line="3971"/>
        <location filename="../ui/main_window.py" line="6258"/>
        <source>Colour Cycling</source>
        <translation>Farbzyklen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3961"/>
        <source>Colour cycling applies to indexed documents.</source>
        <translation>Farbzyklen gelten für indizierte Dokumente.</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3981"/>
        <source>Colour Cycle</source>
        <translation>Farbzyklus</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3999"/>
        <source>Extract Palette</source>
        <translation>Palette extrahieren</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4010"/>
        <location filename="../ui/main_window.py" line="4030"/>
        <location filename="../ui/main_window.py" line="4040"/>
        <source>Palette Swap</source>
        <translation>Palettentausch</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4011"/>
        <source>Palette swap applies to indexed documents.</source>
        <translation>Der Palettentausch gilt für indizierte Dokumente.</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4065"/>
        <location filename="../ui/main_window.py" line="4075"/>
        <source>Convert to Indexed</source>
        <translation>In Indexfarben konvertieren</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4097"/>
        <location filename="../ui/main_window.py" line="4107"/>
        <source>Convert to RGBA</source>
        <translation>In RGBA konvertieren</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4235"/>
        <source>Register Selection</source>
        <translation>Auswahl registrieren</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4328"/>
        <source>Choose a new folder for the imported project</source>
        <translation>Neuen Ordner für das importierte Projekt wählen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4337"/>
        <source>&quot;%1&quot; already exists. Choose a name for a new folder.</source>
        <translation>„%1“ ist bereits vorhanden. Wählen Sie einen Namen für einen neuen Ordner.</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4364"/>
        <source>Imported Project</source>
        <translation>Importiertes Projekt</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4606"/>
        <source>Open Project</source>
        <translation>Projekt öffnen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4637"/>
        <source>Cloud project name:</source>
        <translation>Name des Cloud-Projekts:</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4642"/>
        <source>Enter a project name.</source>
        <translation>Geben Sie einen Projektnamen ein.</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4651"/>
        <source>Connect to a cloud provider first.</source>
        <translation>Verbinden Sie sich zuerst mit einem Cloud-Anbieter.</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4685"/>
        <source>Cloud status: —</source>
        <translation>Cloud-Status: —</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4693"/>
        <source>Cloud status: Up to date</source>
        <translation>Cloud-Status: Aktuell</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4695"/>
        <source>Cloud status: Not yet saved to cloud</source>
        <translation>Cloud-Status: Noch nicht in der Cloud gespeichert</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4697"/>
        <source>Cloud status: Newer version in cloud</source>
        <translation>Cloud-Status: Neuere Version in der Cloud</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4698"/>
        <source>Cloud status: Diverged</source>
        <translation>Cloud-Status: Abweichend</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4704"/>
        <source>Real-time</source>
        <translation>Echtzeit</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4707"/>
        <location filename="../ui/main_window.py" line="4948"/>
        <source>Open a document first.</source>
        <translation>Öffnen Sie zuerst ein Dokument.</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4709"/>
        <source>Your member id:</source>
        <translation>Ihre Mitglieds-ID:</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4746"/>
        <source>Real-time. {msg}</source>
        <translation>Echtzeit. {msg}</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4748"/>
        <source>Real-time: {msg}</source>
        <translation>Echtzeit: {msg}</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4932"/>
        <source>Merge</source>
        <translation>Zusammenführen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4943"/>
        <source>Save to Cloud</source>
        <translation>In Cloud speichern</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4965"/>
        <source>Open from Cloud</source>
        <translation>Aus Cloud öffnen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4983"/>
        <location filename="../ui/main_window.py" line="5112"/>
        <source>Cloud Version History</source>
        <translation>Cloud-Versionsverlauf</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5078"/>
        <source>Saved to cloud.</source>
        <translation>In der Cloud gespeichert.</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5085"/>
        <source>Cloud Project</source>
        <translation>Cloud-Projekt</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5087"/>
        <source>Recovered</source>
        <translation>Wiederhergestellt</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5095"/>
        <source>Restored from cloud.</source>
        <translation>Aus der Cloud wiederhergestellt.</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5113"/>
        <source>No versions found for this project.</source>
        <translation>Für dieses Projekt wurden keine Versionen gefunden.</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5147"/>
        <source>Cloud</source>
        <translation>Cloud</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5273"/>
        <source>Clear Selection</source>
        <translation>Auswahlinhalt löschen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5388"/>
        <source>Flip Horizontal</source>
        <translation>Horizontal spiegeln</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5391"/>
        <source>Flip Vertical</source>
        <translation>Vertikal spiegeln</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5395"/>
        <source>Rotate 90° CW</source>
        <translation>90° rechts drehen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5400"/>
        <source>Rotate 90° CCW</source>
        <translation>90° links drehen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5421"/>
        <location filename="../ui/main_window.py" line="5426"/>
        <location filename="../ui/main_window.py" line="5434"/>
        <location filename="../ui/main_window.py" line="5445"/>
        <location filename="../ui/main_window.py" line="5452"/>
        <source>Scale Canvas</source>
        <translation>Arbeitsfläche skalieren</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5481"/>
        <location filename="../ui/main_window.py" line="5486"/>
        <source>Canvas Size</source>
        <translation>Arbeitsflächengröße</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5508"/>
        <source>Rotate (RotSprite)</source>
        <translation>Drehen (RotSprite)</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5732"/>
        <source>Pixel-perfect interface: the change applies the next time the application starts.</source>
        <translation>Pixelgenaue Oberfläche: Die Änderung wird beim nächsten Start der Anwendung wirksam.</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5860"/>
        <location filename="../ui/main_window.py" line="5871"/>
        <source>Open Tileset Image</source>
        <translation>Tileset-Bild öffnen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5862"/>
        <source>Images (*.png *.jpg *.jpeg *.bmp *.gif)</source>
        <translation>Bilder (*.png *.jpg *.jpeg *.bmp *.gif)</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5886"/>
        <source>New Tileset</source>
        <translation>Neues Tileset</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5896"/>
        <source>Add Tileset</source>
        <translation>Tileset hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5906"/>
        <location filename="../ui/main_window.py" line="5957"/>
        <source>Attach Tileset</source>
        <translation>Tileset zuordnen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5919"/>
        <source>Tilemap</source>
        <translation>Tilemap</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5922"/>
        <source>Layer 1</source>
        <translation>Ebene 1</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5929"/>
        <source>Add Tilemap</source>
        <translation>Tilemap hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5949"/>
        <source>Import Tilemap</source>
        <translation>Tilemap importieren</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5981"/>
        <source>Export Tiled Map</source>
        <translation>Tiled-Map exportieren</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5982"/>
        <source>There is no tilemap to export.</source>
        <translation>Es gibt keine Tilemap zum Exportieren.</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6010"/>
        <source>Exporting…</source>
        <translation>Wird exportiert…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6015"/>
        <source>Exporting %1 of %2…</source>
        <translation>%1 von %2 wird exportiert…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6058"/>
        <source>Export Failed</source>
        <translation>Export fehlgeschlagen</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/main_window.py" line="6060"/>
        <source>%n export target(s) failed:
%2</source>
        <translation>
            <numerusform>%n Exportziel fehlgeschlagen:
%2</numerusform>
            <numerusform>%n Exportziele fehlgeschlagen:
%2</numerusform>
        </translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/main_window.py" line="6068"/>
        <source>Export complete (%n file(s)).</source>
        <translation>
            <numerusform>Export abgeschlossen (%n Datei).</numerusform>
            <numerusform>Export abgeschlossen (%n Dateien).</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6118"/>
        <source>Automation</source>
        <translation>Automatisierung</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6140"/>
        <source>Automation Error</source>
        <translation>Automatisierungsfehler</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6158"/>
        <source>Running automation…</source>
        <translation>Automatisierung wird ausgeführt…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6204"/>
        <source>Assistant edit</source>
        <translation>Assistentenbearbeitung</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6246"/>
        <source>PixelArt Creator</source>
        <translation>PixelArt Creator</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6248"/>
        <source>Tools</source>
        <translation>Werkzeuge</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6249"/>
        <source>Palette</source>
        <translation>Palette</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6250"/>
        <source>Symmetry</source>
        <translation>Symmetrie</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6251"/>
        <source>Layers</source>
        <translation>Ebenen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6252"/>
        <source>Timeline</source>
        <translation>Zeitleiste</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6253"/>
        <source>Onion Skin</source>
        <translation>Zwiebelschichten</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6254"/>
        <source>Frame Tags</source>
        <translation>Frame-Tags</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6255"/>
        <source>Palette Editor</source>
        <translation>Paletteneditor</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6256"/>
        <source>Constraints</source>
        <translation>Einschränkungen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6257"/>
        <source>Shade Ramps</source>
        <translation>Schattierungsverläufe</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6259"/>
        <source>Analytics</source>
        <translation>Analyse</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6260"/>
        <source>Tileset Editor</source>
        <translation>Tileset-Editor</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6261"/>
        <source>Tilemap Layers</source>
        <translation>Tilemap-Ebenen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6262"/>
        <source>Tilemap Canvas</source>
        <translation>Tilemap-Arbeitsfläche</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6263"/>
        <source>Batch Export</source>
        <translation>Stapelexport</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6264"/>
        <source>Macros</source>
        <translation>Makros</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6265"/>
        <source>Script Runner</source>
        <translation>Skriptausführung</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6266"/>
        <source>Plugins</source>
        <translation>Plugins</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6267"/>
        <source>Batch Recolour</source>
        <translation>Stapelumfärbung</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6268"/>
        <source>Procedural Generation</source>
        <translation>Prozedurale Generierung</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6269"/>
        <source>Shared Projects</source>
        <translation>Geteilte Projekte</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6270"/>
        <source>Comments</source>
        <translation>Kommentare</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6271"/>
        <source>Presence</source>
        <translation>Anwesenheit</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6272"/>
        <source>Branching</source>
        <translation>Branching</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6273"/>
        <source>Asset Library</source>
        <translation>Asset-Bibliothek</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6274"/>
        <source>Asset Search</source>
        <translation>Asset-Suche</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6275"/>
        <source>Asset Tagging</source>
        <translation>Asset-Tagging</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6276"/>
        <source>Dependency Graph</source>
        <translation>Abhängigkeitsdiagramm</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6277"/>
        <source>Asset Versions</source>
        <translation>Asset-Versionen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6278"/>
        <source>Asset Reuse</source>
        <translation>Asset-Wiederverwendung</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6282"/>
        <source>Real-Size Preview</source>
        <translation>Vorschau in Originalgröße</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6283"/>
        <source>Timelapse</source>
        <translation>Zeitraffer</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6284"/>
        <source>Reopened Recording</source>
        <translation>Wieder geöffnete Aufnahme</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6285"/>
        <source>Open documents</source>
        <translation>Geöffnete Dokumente</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6286"/>
        <source>Floating selection status</source>
        <translation>Status der schwebenden Auswahl</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6290"/>
        <source>Pencil</source>
        <translation>Stift</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6291"/>
        <source>Eraser</source>
        <translation>Radiergummi</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6292"/>
        <source>Fill</source>
        <translation>Füllen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6293"/>
        <source>Line</source>
        <translation>Linie</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6294"/>
        <source>Colour picker</source>
        <translation>Pipette</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6295"/>
        <source>Rectangle</source>
        <translation>Rechteck</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6296"/>
        <source>Ellipse</source>
        <translation>Ellipse</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6297"/>
        <source>Rectangle select</source>
        <translation>Rechteckauswahl</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6298"/>
        <source>Lasso select</source>
        <translation>Lasso-Auswahl</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6299"/>
        <source>Magic wand</source>
        <translation>Zauberstab</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6300"/>
        <location filename="../ui/main_window.py" line="6359"/>
        <source>Dither</source>
        <translation>Dithering</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6309"/>
        <source>&amp;New</source>
        <translation>Neu</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6310"/>
        <source>&amp;Open…</source>
        <translation>Öffnen…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6311"/>
        <source>&amp;Save</source>
        <translation>Speichern</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6312"/>
        <source>Save &amp;As…</source>
        <translation>Speichern unter…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6313"/>
        <source>&amp;Export…</source>
        <translation>Exportieren…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6314"/>
        <source>&amp;Close</source>
        <translation>Schließen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6316"/>
        <source>&amp;Connect…</source>
        <translation>Verbinden…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6317"/>
        <source>&amp;Disconnect</source>
        <translation>Verbindung trennen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6318"/>
        <source>&amp;Save to Cloud…</source>
        <translation>In Cloud speichern…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6319"/>
        <source>&amp;Open from Cloud…</source>
        <translation>Aus Cloud öffnen…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6320"/>
        <source>&amp;Version History…</source>
        <translation>Versionsverlauf…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6322"/>
        <source>Start &amp;Real-time…</source>
        <translation>Echtzeit starten…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6323"/>
        <source>Stop Real-&amp;time</source>
        <translation>Echtzeit beenden</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6324"/>
        <source>Show &amp;Live Cursors</source>
        <translation>Live-Cursor anzeigen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6325"/>
        <source>Zoom &amp;In</source>
        <translation>Hineinzoomen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6326"/>
        <source>Zoom &amp;Out</source>
        <translation>Herauszoomen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6327"/>
        <source>&amp;Fit to View</source>
        <translation>An Ansicht anpassen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6328"/>
        <source>Fit to &amp;Content</source>
        <translation>An Inhalt anpassen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6329"/>
        <source>Show &amp;Grid</source>
        <translation>Raster anzeigen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6330"/>
        <source>&amp;Snap to Grid</source>
        <translation>Am Raster ausrichten</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6331"/>
        <source>&amp;Anti-aliasing Off</source>
        <translation>Kantenglättung aus</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6332"/>
        <source>&amp;Tiled Mode</source>
        <translation>Tile-Modus</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6333"/>
        <source>Light</source>
        <translation>Hell</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6334"/>
        <source>Dark</source>
        <translation>Dunkel</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6337"/>
        <source>New Tileset from Image…</source>
        <translation>Neues Tileset aus Bild…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6338"/>
        <source>New Tilemap</source>
        <translation>Neue Tilemap</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6339"/>
        <source>Import Tiled JSON…</source>
        <translation>Tiled-JSON importieren…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6340"/>
        <source>Export Tiled JSON…</source>
        <translation>Tiled-JSON exportieren…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6341"/>
        <source>Stamp Tool</source>
        <translation>Stempelwerkzeug</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6342"/>
        <source>Place the selected tile</source>
        <translation>Ausgewähltes Tile platzieren</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6343"/>
        <source>Tile Eraser</source>
        <translation>Tile-Radiergummi</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6344"/>
        <source>Clear the target cell</source>
        <translation>Zielzelle leeren</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6345"/>
        <source>Rectangle Fill</source>
        <translation>Rechteckfüllung</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6347"/>
        <source>Fill a dragged rectangle with the selected tile</source>
        <translation>Aufgezogenes Rechteck mit dem ausgewählten Tile füllen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6349"/>
        <source>Flip Stamp Horizontal</source>
        <translation>Stempel horizontal spiegeln</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6350"/>
        <source>Flip Stamp Vertical</source>
        <translation>Stempel vertikal spiegeln</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6351"/>
        <source>Rotate Stamp 90° CW</source>
        <translation>Stempel 90° rechts drehen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6355"/>
        <source>Fille&amp;d Shapes</source>
        <translation>Gefüllte Formen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6356"/>
        <source>&amp;Pixel Perfect</source>
        <translation>Pixel Perfect</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6357"/>
        <source>Tolerance</source>
        <translation>Toleranz</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6358"/>
        <source>Magic-wand tolerance</source>
        <translation>Toleranz des Zauberstabs</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6360"/>
        <source>Dither mode</source>
        <translation>Dithering-Modus</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6361"/>
        <source>Ordered (Bayer)</source>
        <translation>Geordnet (Bayer)</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6362"/>
        <source>Floyd–Steinberg</source>
        <translation>Floyd–Steinberg</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6363"/>
        <source>&amp;Extract from Image…</source>
        <translation>Aus Bild extrahieren…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6364"/>
        <source>Palette &amp;Swap…</source>
        <translation>Palettentausch…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6366"/>
        <source>Convert to Inde&amp;xed</source>
        <translation>In Indexfarben konvertieren</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6367"/>
        <source>&amp;Convert to RGBA</source>
        <translation>In RGBA konvertieren</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6369"/>
        <source>Select &amp;All</source>
        <translation>Alles auswählen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6370"/>
        <source>&amp;Deselect</source>
        <translation>Auswahl aufheben</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6371"/>
        <source>&amp;Invert Selection</source>
        <translation>Auswahl umkehren</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6372"/>
        <source>&amp;Clear Selection</source>
        <translation>Auswahlinhalt löschen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6374"/>
        <source>Flip &amp;Horizontal</source>
        <translation>Horizontal spiegeln</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6375"/>
        <source>Flip &amp;Vertical</source>
        <translation>Vertikal spiegeln</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6376"/>
        <source>Rotate 90° C&amp;W</source>
        <translation>90° rechts drehen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6377"/>
        <source>Rotate 90° &amp;CCW</source>
        <translation>90° links drehen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6378"/>
        <source>&amp;Scale…</source>
        <translation>Skalieren…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6379"/>
        <source>Canvas S&amp;ize…</source>
        <translation>Arbeitsflächengröße…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6380"/>
        <source>&amp;Rotate (RotSprite)…</source>
        <translation>Drehen (RotSprite)…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6382"/>
        <source>Guides &amp;&amp; &amp;Rulers</source>
        <translation>Hilfslinien &amp;&amp; Lineale</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6383"/>
        <source>&amp;Isometric Grid</source>
        <translation>Isometrisches Raster</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6384"/>
        <source>&amp;Configure Isometric Grid…</source>
        <translation>Isometrisches Raster konfigurieren…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6385"/>
        <source>&amp;Perspective Grid</source>
        <translation>Perspektivraster</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6386"/>
        <source>Confi&amp;gure Perspective…</source>
        <translation>Perspektive konfigurieren…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6387"/>
        <source>&amp;New View</source>
        <translation>Neue Ansicht</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6388"/>
        <source>Reference &amp;Board</source>
        <translation>Referenzboard</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6390"/>
        <source>&amp;File</source>
        <translation>Datei</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6391"/>
        <source>&amp;Edit</source>
        <translation>Bearbeiten</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6392"/>
        <source>&amp;Select</source>
        <translation>Auswahl</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6393"/>
        <source>&amp;Image</source>
        <translation>Bild</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6394"/>
        <source>&amp;View</source>
        <translation>Ansicht</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6395"/>
        <source>Visual Ai&amp;ds</source>
        <translation>Visuelle Hilfen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6396"/>
        <source>&amp;Palette</source>
        <translation>Palette</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6397"/>
        <source>Tile&amp;map</source>
        <translation>Tilemap</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6398"/>
        <source>&amp;Automation</source>
        <translation>Automatisierung</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6399"/>
        <source>&amp;Cloud</source>
        <translation>Cloud</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6400"/>
        <source>&amp;Library</source>
        <translation>Bibliothek</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6402"/>
        <source>&amp;Register Active Document…</source>
        <translation>Aktives Dokument registrieren…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6404"/>
        <source>Register &amp;Selection…</source>
        <translation>Auswahl registrieren…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6405"/>
        <source>&amp;Import Asset…</source>
        <translation>Asset importieren…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6406"/>
        <source>&amp;Export Asset…</source>
        <translation>Asset exportieren…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6407"/>
        <source>Export Project &amp;Bundle…</source>
        <translation>Projektpaket exportieren…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6408"/>
        <source>I&amp;mport Project Bundle…</source>
        <translation>Projektpaket importieren…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6409"/>
        <source>&amp;Theme</source>
        <translation>Design</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6410"/>
        <source>La&amp;nguage</source>
        <translation>Sprache</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6411"/>
        <source>&amp;Help</source>
        <translation>Hilfe</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6412"/>
        <source>&amp;User Guide</source>
        <translation>Benutzerhandbuch</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6413"/>
        <source>&amp;About PixelArt Creator</source>
        <translation>Über PixelArt Creator</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6418"/>
        <source>Washi &amp;&amp; Kintsugi</source>
        <translation>Washi &amp;&amp; Kintsugi</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6419"/>
        <source>Edo Night</source>
        <translation>Edo Night</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6420"/>
        <source>Arcade Kikko</source>
        <translation>Arcade Kikko</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6426"/>
        <source>&amp;Style</source>
        <translation>Stil</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6427"/>
        <source>Choose the visual style</source>
        <translation>Visuellen Stil wählen</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6430"/>
        <source>Use system &amp;font</source>
        <translation>Systemschrift verwenden</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6432"/>
        <source>Use the operating system&apos;s interface font instead of Nifen Art</source>
        <translation>Die Oberflächenschrift des Betriebssystems statt Nifen Art verwenden</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6435"/>
        <source>Pixel-perfect &amp;interface</source>
        <translation>Pixelgenaue Oberfläche</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6438"/>
        <source>Scale the interface by whole numbers only (next launch)</source>
        <translation>Oberfläche nur ganzzahlig skalieren (beim nächsten Start)</translation>
    </message>
</context>
<context>
    <name>New_Document_Dialog</name>
    <message>
        <location filename="../ui/new_document_dialog.py" line="81"/>
        <source>New Document</source>
        <translation>Neues Dokument</translation>
    </message>
    <message>
        <location filename="../ui/new_document_dialog.py" line="82"/>
        <source>New document dialog</source>
        <translation>Dialog für neues Dokument</translation>
    </message>
    <message>
        <location filename="../ui/new_document_dialog.py" line="83"/>
        <source>Document width in pixels</source>
        <translation>Dokumentbreite in Pixeln</translation>
    </message>
    <message>
        <location filename="../ui/new_document_dialog.py" line="84"/>
        <source>Document height in pixels</source>
        <translation>Dokumenthöhe in Pixeln</translation>
    </message>
    <message>
        <location filename="../ui/new_document_dialog.py" line="85"/>
        <source>Width (px)</source>
        <translation>Breite (px)</translation>
    </message>
    <message>
        <location filename="../ui/new_document_dialog.py" line="86"/>
        <source>Height (px)</source>
        <translation>Höhe (px)</translation>
    </message>
</context>
<context>
    <name>Onion_Skin_Controls</name>
    <message>
        <location filename="../ui/onion_skin_controls.py" line="108"/>
        <location filename="../ui/onion_skin_controls.py" line="176"/>
        <source>Previous frames</source>
        <extracomment>Emitted with the current :class:`OnionSettings` on any change (live update).</extracomment>
        <translation>Vorherige Frames</translation>
    </message>
    <message>
        <location filename="../ui/onion_skin_controls.py" line="109"/>
        <location filename="../ui/onion_skin_controls.py" line="177"/>
        <source>Next frames</source>
        <translation>Nächste Frames</translation>
    </message>
    <message>
        <location filename="../ui/onion_skin_controls.py" line="135"/>
        <location filename="../ui/onion_skin_controls.py" line="183"/>
        <source>Previous-frame tint</source>
        <translation>Tönung vorheriger Frames</translation>
    </message>
    <message>
        <location filename="../ui/onion_skin_controls.py" line="142"/>
        <location filename="../ui/onion_skin_controls.py" line="185"/>
        <source>Next-frame tint</source>
        <translation>Tönung nächster Frames</translation>
    </message>
    <message>
        <location filename="../ui/onion_skin_controls.py" line="173"/>
        <source>Onion skin controls</source>
        <translation>Steuerung der Zwiebelschichten</translation>
    </message>
    <message>
        <location filename="../ui/onion_skin_controls.py" line="174"/>
        <source>Enable onion skinning</source>
        <translation>Zwiebelschichten aktivieren</translation>
    </message>
    <message>
        <location filename="../ui/onion_skin_controls.py" line="175"/>
        <source>Onion skin toggle</source>
        <translation>Zwiebelschichten umschalten</translation>
    </message>
    <message>
        <location filename="../ui/onion_skin_controls.py" line="178"/>
        <source>Previous onion frame count</source>
        <translation>Anzahl vorheriger Zwiebelschicht-Frames</translation>
    </message>
    <message>
        <location filename="../ui/onion_skin_controls.py" line="179"/>
        <source>How many earlier frames to ghost</source>
        <translation>Anzahl früherer Frames, die als Geisterbild eingeblendet werden</translation>
    </message>
    <message>
        <location filename="../ui/onion_skin_controls.py" line="180"/>
        <source>Next onion frame count</source>
        <translation>Anzahl nächster Zwiebelschicht-Frames</translation>
    </message>
    <message>
        <location filename="../ui/onion_skin_controls.py" line="181"/>
        <source>How many later frames to ghost</source>
        <translation>Anzahl späterer Frames, die als Geisterbild eingeblendet werden</translation>
    </message>
    <message>
        <location filename="../ui/onion_skin_controls.py" line="182"/>
        <location filename="../ui/onion_skin_controls.py" line="184"/>
        <source>Tint…</source>
        <translation>Tönung…</translation>
    </message>
</context>
<context>
    <name>Overwrite_Confirm_Dialog</name>
    <message>
        <location filename="../ui/overwrite_confirm_dialog.py" line="76"/>
        <source>Overwrite Existing Pixels?</source>
        <translation>Vorhandene Pixel überschreiben?</translation>
    </message>
    <message>
        <location filename="../ui/overwrite_confirm_dialog.py" line="77"/>
        <location filename="../ui/project_prefs_actions.py" line="223"/>
        <source>Overwrite existing pixels confirmation</source>
        <translation>Bestätigung: Vorhandene Pixel überschreiben</translation>
    </message>
    <message>
        <location filename="../ui/overwrite_confirm_dialog.py" line="80"/>
        <source>The destination already has pixels on it. Continuing replaces that content. This can be undone.</source>
        <translation>Am Ziel sind bereits Pixel vorhanden. Wenn Sie fortfahren, wird dieser Inhalt ersetzt. Dies lässt sich rückgängig machen.</translation>
    </message>
    <message>
        <location filename="../ui/overwrite_confirm_dialog.py" line="84"/>
        <source>Overwrite warning</source>
        <translation>Warnung zum Überschreiben</translation>
    </message>
    <message>
        <location filename="../ui/overwrite_confirm_dialog.py" line="85"/>
        <source>Don&apos;t ask again for this project</source>
        <translation>Für dieses Projekt nicht erneut fragen</translation>
    </message>
    <message>
        <location filename="../ui/overwrite_confirm_dialog.py" line="87"/>
        <source>Suppress this confirmation for the current project</source>
        <translation>Diese Bestätigung für das aktuelle Projekt unterdrücken</translation>
    </message>
    <message>
        <location filename="../ui/overwrite_confirm_dialog.py" line="91"/>
        <location filename="../ui/overwrite_confirm_dialog.py" line="92"/>
        <source>Continue</source>
        <translation>Weiter</translation>
    </message>
    <message>
        <location filename="../ui/overwrite_confirm_dialog.py" line="95"/>
        <location filename="../ui/overwrite_confirm_dialog.py" line="96"/>
        <source>Cancel</source>
        <translation>Abbrechen</translation>
    </message>
</context>
<context>
    <name>Palette_Analytics_View</name>
    <message>
        <location filename="../ui/palette_analytics_view.py" line="171"/>
        <source>Palette Analytics</source>
        <extracomment>Edge of a colour-swatch icon in the table, px (presentation-only sizing). Debounce window (ms) coalescing a burst of deferred refresh requests into a single buffer scan (presentation-only timing, not a domain tuning value — cf. _SWATCH_PX). Short enough to feel instant when the dock becomes visible.</extracomment>
        <translation>Palettenanalyse</translation>
    </message>
    <message>
        <location filename="../ui/palette_analytics_view.py" line="172"/>
        <source>Palette analytics view</source>
        <translation>Ansicht der Palettenanalyse</translation>
    </message>
    <message>
        <location filename="../ui/palette_analytics_view.py" line="173"/>
        <source>Colour usage counts</source>
        <translation>Häufigkeit der Farbverwendung</translation>
    </message>
    <message>
        <location filename="../ui/palette_analytics_view.py" line="175"/>
        <source>Colour / Index</source>
        <translation>Farbe / Index</translation>
    </message>
    <message>
        <location filename="../ui/palette_analytics_view.py" line="175"/>
        <source>Usage count</source>
        <translation>Anzahl der Verwendungen</translation>
    </message>
    <message>
        <location filename="../ui/palette_analytics_view.py" line="177"/>
        <source>Refresh</source>
        <translation>Aktualisieren</translation>
    </message>
</context>
<context>
    <name>Palette_Constraint_Panel</name>
    <message>
        <location filename="../ui/palette_constraint_panel.py" line="60"/>
        <source>Constrain to Hardware Palette</source>
        <extracomment>Preset identifiers routed back to the shell (which owns the logic call). Emitted with a preset id (``PRESET_NES`` / ``PRESET_GAME_BOY``) on click.</extracomment>
        <translation>Auf Hardware-Palette beschränken</translation>
    </message>
    <message>
        <location filename="../ui/palette_constraint_panel.py" line="61"/>
        <source>Palette constraint presets</source>
        <translation>Voreinstellungen zur Palettenbeschränkung</translation>
    </message>
    <message>
        <location filename="../ui/palette_constraint_panel.py" line="62"/>
        <source>Constrain to NES</source>
        <translation>Auf NES beschränken</translation>
    </message>
    <message>
        <location filename="../ui/palette_constraint_panel.py" line="63"/>
        <source>Constrain to Game Boy</source>
        <translation>Auf Game Boy beschränken</translation>
    </message>
</context>
<context>
    <name>Palette_Editor_Panel</name>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="226"/>
        <location filename="../ui/palette_editor_panel.py" line="230"/>
        <source>Add Colour</source>
        <extracomment>Edge of an editor swatch icon, px (presentation-only sizing). Maps a save/open dialog filter label to the ``palette_io`` format token. Emitted with an RGBA tuple when a swatch is selected (sets active colour).</extracomment>
        <translation>Farbe hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="226"/>
        <source>The palette is full.</source>
        <translation>Die Palette ist voll.</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="245"/>
        <source>Remove Colour</source>
        <translation>Farbe entfernen</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="257"/>
        <location filename="../ui/palette_editor_panel.py" line="271"/>
        <source>Reorder Palette</source>
        <translation>Palette umordnen</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="280"/>
        <location filename="../ui/palette_editor_panel.py" line="291"/>
        <source>Export Palette</source>
        <translation>Palette exportieren</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="302"/>
        <location filename="../ui/palette_editor_panel.py" line="314"/>
        <location filename="../ui/palette_editor_panel.py" line="320"/>
        <source>Import Palette</source>
        <translation>Palette importieren</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="334"/>
        <source>Palette Editor</source>
        <translation>Paletteneditor</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="335"/>
        <source>Palette editor panel</source>
        <translation>Bedienfeld des Paletteneditors</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="336"/>
        <source>Editable colour palette</source>
        <translation>Bearbeitbare Farbpalette</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="337"/>
        <source>Add</source>
        <translation>Hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="338"/>
        <source>Add the active colour</source>
        <translation>Aktive Farbe hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="339"/>
        <source>Remove</source>
        <translation>Entfernen</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="340"/>
        <source>Move Up</source>
        <translation>Nach oben</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="341"/>
        <source>Move Down</source>
        <translation>Nach unten</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="342"/>
        <source>Import…</source>
        <translation>Importieren…</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="343"/>
        <source>Export…</source>
        <translation>Exportieren…</translation>
    </message>
</context>
<context>
    <name>Palette_Panel</name>
    <message>
        <location filename="../ui/main_window.py" line="685"/>
        <source>Colour palette</source>
        <extracomment>Stable cloud recovery-slot key for the working document when no named cloud project is active (presentation-only identifier, not a domain tuning value). A sensible starter palette for a new document (usability, not a spec value). Swatch icon edge, px (presentation-only sizing, not a domain tuning value). Filename of the app-level Favourites store under AppConfigLocation (ADR-0004). Longest edge of a RotSprite preview thumbnail, px (presentation-only sizing, not a domain tuning value — cf. _SWATCH_PX). Tool ids whose stroke WRITES the active colour to the buffer: the value written is ``ctx.paint_value()`` / ``ctx.active_color`` itself, not merely a live-preview tint. These five run under REQ-P3-UI-006 leg (2) from a completed colour-hub pick; the other six tool ids (eraser, the three selection tools, picker, dither) hide the hub&apos;s wheel/value/numeric/harmony pick surface (``set_pick_surface_visible``) and never run from a hub pick, even a Favourites activation (SC-U006-13). Tool identifiers, not numeric tuning values, so this stays a set of the tools&apos; own ``tool_id`` class attributes rather than a `constants.py` entry. FIX 3 (2026-08-24 field defect, RC-1 follow-up). Every right-hand &quot;workflow&quot; panel is tabified into ONE dock group (``_add_workflow_dock``), and a Qt tab group&apos;s minimum width is the MAXIMUM over its members&apos; own content-derived ``minimumSizeHint()`` — verified up to 766 px for one panel (probe-runtime-canvas-20260824.py). That floor overrides FIX 1&apos;s ``CANVAS_PANE_WIDTH_RATIO`` split regardless of window width, so no per-panel edit can fix it: the override has to happen once, here, at the single place every workflow dock is created. Overriding ``QWidget.setMinimumWidth()`` on the panel (verified empirically to lower ``QDockWidget.minimumSizeHint()`` even though the panel&apos;s own ``minimumSizeHint()`` is unchanged and content can clip below it — Qt&apos;s dock layout consults the explicit minimum, not the generic ``QLayoutItem.minimumSize()`` ``expandedTo`` rule) is presentation sizing, not a domain tuning value, so it stays local exactly like _SWATCH_PX / _PREVIEW_MAX_EDGE_PX above — see the FIX-3 report note requesting this be promoted to logic/constants.py (a logic-layer surface) as e.g. ``WORKFLOW_DOCK_MIN_WIDTH_PX`` rather than reached into from here. Object names Qt gives a dock&apos;s two title-bar buttons. Qt builds their accessible names and descriptions from its own catalogue and does not keep them current across a language switch, so ``Main_Window`` reads the active texts from a fresh dock and sets them on every dock it holds. FIX 3 (2026-08-24 field defect). Bound on ``Main_Window._settle_width()``&apos;s event-flush loop (presentation-only startup timing, not a domain tuning value — cf. _SWATCH_PX / _PREVIEW_MAX_EDGE_PX above). Observed settling in 2 passes on the probe&apos;s offscreen run; this leaves generous headroom without risking an unbounded/hanging wait on a layout that never settles. FIX 1 (2026-08-24 field defect, RC-1 follow-up on the earlier FIX 1). The window was never given an explicit default size; Qt sized it to its layout hint, which on a real desktop happened to land the canvas at only ~10% of the window even after the FIX 1/FIX 3 dock-splitting work above, because that split is a RATIO of whatever width the window already has -- a window with no deliberate width defeats a width RATIO. Fraction of the primary screen&apos;s *available* geometry (excludes taskbars/docks) the window claims on first launch, absent any saved geometry restore (presentation-only startup sizing, not a domain tuning value -- cf. _WORKFLOW_DOCK_MIN_WIDTH_PX / _SWATCH_PX above). Report note: a candidate for promotion to logic/constants.py as e.g. DEFAULT_LAUNCH_SIZE_RATIO, exactly like that floor&apos;s own promotion note -- left local here on the same precedent.</extracomment>
        <translation>Farbpalette</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="686"/>
        <source>Palette panel</source>
        <translation>Palettenbedienfeld</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="687"/>
        <source>Colour mode</source>
        <translation>Farbmodus</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="692"/>
        <source>Mode: Indexed</source>
        <translation>Modus: Indexfarben</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="694"/>
        <source>Mode: RGBA</source>
        <translation>Modus: RGBA</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="696"/>
        <source>Mode: —</source>
        <translation>Modus: —</translation>
    </message>
</context>
<context>
    <name>Palette_Swap_Dialog</name>
    <message>
        <location filename="../ui/palette_swap_dialog.py" line="106"/>
        <source>Palette Swap</source>
        <translation>Palettentausch</translation>
    </message>
    <message>
        <location filename="../ui/palette_swap_dialog.py" line="107"/>
        <source>Palette swap dialog</source>
        <translation>Dialog zum Palettentausch</translation>
    </message>
    <message>
        <location filename="../ui/palette_swap_dialog.py" line="108"/>
        <source>From index</source>
        <translation>Von Index</translation>
    </message>
    <message>
        <location filename="../ui/palette_swap_dialog.py" line="109"/>
        <source>To index</source>
        <translation>Nach Index</translation>
    </message>
    <message>
        <location filename="../ui/palette_swap_dialog.py" line="110"/>
        <source>Source index</source>
        <translation>Quellindex</translation>
    </message>
    <message>
        <location filename="../ui/palette_swap_dialog.py" line="111"/>
        <source>Target index</source>
        <translation>Zielindex</translation>
    </message>
    <message>
        <location filename="../ui/palette_swap_dialog.py" line="112"/>
        <source>Add</source>
        <translation>Hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/palette_swap_dialog.py" line="113"/>
        <source>Remove</source>
        <translation>Entfernen</translation>
    </message>
    <message>
        <location filename="../ui/palette_swap_dialog.py" line="114"/>
        <source>Index remap entries</source>
        <translation>Einträge der Indexneuzuordnung</translation>
    </message>
</context>
<context>
    <name>Playback_Controls</name>
    <message>
        <location filename="../ui/playback_controls.py" line="364"/>
        <source>Loop</source>
        <extracomment>Type of the per-tick step yielded by the sequencing engine: (index, ms). Emitted with the frame index to display on each playback tick (scrub-like). Emitted ``True`` when playback becomes active, ``False`` when it halts. The shell suppresses onion skinning while active (CL-11).</extracomment>
        <translation>Schleife</translation>
    </message>
    <message>
        <location filename="../ui/playback_controls.py" line="365"/>
        <source>Once</source>
        <translation>Einmal</translation>
    </message>
    <message>
        <location filename="../ui/playback_controls.py" line="366"/>
        <source>Ping-Pong</source>
        <translation>Ping-Pong</translation>
    </message>
    <message>
        <location filename="../ui/playback_controls.py" line="367"/>
        <source>Reverse</source>
        <translation>Rückwärts</translation>
    </message>
    <message>
        <location filename="../ui/playback_controls.py" line="372"/>
        <source>Playback controls</source>
        <translation>Wiedergabesteuerung</translation>
    </message>
    <message>
        <location filename="../ui/playback_controls.py" line="373"/>
        <location filename="../ui/playback_controls.py" line="375"/>
        <source>Play</source>
        <translation>Abspielen</translation>
    </message>
    <message>
        <location filename="../ui/playback_controls.py" line="374"/>
        <source>Play (Space)</source>
        <translation>Abspielen (Space)</translation>
    </message>
    <message>
        <location filename="../ui/playback_controls.py" line="376"/>
        <location filename="../ui/playback_controls.py" line="378"/>
        <source>Pause</source>
        <translation>Pause</translation>
    </message>
    <message>
        <location filename="../ui/playback_controls.py" line="377"/>
        <source>Pause (Space)</source>
        <translation>Pause (Space)</translation>
    </message>
    <message>
        <location filename="../ui/playback_controls.py" line="379"/>
        <location filename="../ui/playback_controls.py" line="381"/>
        <source>Stop</source>
        <translation>Stopp</translation>
    </message>
    <message>
        <location filename="../ui/playback_controls.py" line="380"/>
        <source>Stop and return to the start frame</source>
        <translation>Anhalten und zum Start-Frame zurückkehren</translation>
    </message>
    <message>
        <location filename="../ui/playback_controls.py" line="382"/>
        <source>Playback mode</source>
        <translation>Wiedergabemodus</translation>
    </message>
    <message>
        <location filename="../ui/playback_controls.py" line="383"/>
        <source>Global playback mode</source>
        <translation>Globaler Wiedergabemodus</translation>
    </message>
</context>
<context>
    <name>Plugin_Manager_Panel</name>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="138"/>
        <source>Add Plugin Manifest</source>
        <extracomment>Enabled plugin handles keyed by plugin name (view/session state).</extracomment>
        <translation>Plugin-Manifest hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="140"/>
        <source>Manifest files (*.json)</source>
        <translation>Manifestdateien (*.json)</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="149"/>
        <source>Install Failed</source>
        <translation>Installation fehlgeschlagen</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="176"/>
        <source>No Manifest</source>
        <translation>Kein Manifest</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="178"/>
        <source>This plugin has no loaded manifest. Use Add Manifest to load its declared permissions before enabling it.</source>
        <translation>Für dieses Plugin ist kein Manifest geladen. Laden Sie mit „Manifest hinzufügen“ die deklarierten Berechtigungen, bevor Sie es aktivieren.</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="185"/>
        <source>Enable Plugin</source>
        <translation>Plugin aktivieren</translation>
    </message>
    <message>
        <source>Enable %1 and grant it these permissions?

%2

The plugin runs sandboxed and can only edit through reversible commands. It cannot reach the UI, filesystem, or network.</source>
        <translation type="vanished">%1 aktivieren und diese Berechtigungen erteilen?

%2

Das Plugin läuft in einer Sandbox und kann nur über umkehrbare Befehle Änderungen vornehmen. Es hat keinen Zugriff auf die Benutzeroberfläche, das Dateisystem oder das Netzwerk.</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="187"/>
        <source>Enable %1 and approve these permissions?

%2

Plugins are not isolated from your computer. Only enable plugins you trust. These permissions are checked only on requests made through the app&apos;s permission object, not on what the plugin&apos;s own code can do.</source>
        <translation>%1 aktivieren und diese Berechtigungen genehmigen?

%2

Plugins sind nicht von Ihrem Computer isoliert. Aktivieren Sie nur Plugins, denen Sie vertrauen. Diese Berechtigungen werden nur bei Anfragen über das Berechtigungsobjekt der Anwendung geprüft, nicht bei dem, was der eigene Code des Plugins tun kann.</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="203"/>
        <source>Enable Failed</source>
        <translation>Aktivierung fehlgeschlagen</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="234"/>
        <source>enabled</source>
        <translation>aktiviert</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="234"/>
        <source>disabled</source>
        <translation>deaktiviert</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="235"/>
        <source>%1 v%2 — %3</source>
        <translation>%1 v%2 – %3</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="264"/>
        <source>(no manifest loaded — permissions unknown)</source>
        <translation>(kein Manifest geladen – Berechtigungen unbekannt)</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="278"/>
        <source>Read the open document</source>
        <translation>Das geöffnete Dokument lesen</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="280"/>
        <source>Change the document through the app&apos;s commands</source>
        <translation>Das Dokument über die Befehle der Anwendung ändern</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="282"/>
        <source>Add new script commands</source>
        <translation>Neue Skriptbefehle hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="284"/>
        <source>Add new procedural generation commands</source>
        <translation>Neue Befehle zur prozeduralen Generierung hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="299"/>
        <source>Select a plugin to view its permissions.</source>
        <translation>Wählen Sie ein Plugin aus, um dessen Berechtigungen anzuzeigen.</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="309"/>
        <source>Refresh</source>
        <translation>Aktualisieren</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="310"/>
        <source>Add Manifest…</source>
        <translation>Manifest hinzufügen…</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="311"/>
        <source>Enable</source>
        <translation>Aktivieren</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="312"/>
        <source>Disable</source>
        <translation>Deaktivieren</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="313"/>
        <source>Declared permissions:</source>
        <translation>Deklarierte Berechtigungen:</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="314"/>
        <source>Plugin manager</source>
        <translation>Plugin-Manager</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="315"/>
        <source>Discovered and installed plugins</source>
        <translation>Gefundene und installierte Plugins</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="316"/>
        <source>Selected plugin permissions</source>
        <translation>Berechtigungen des ausgewählten Plugins</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="317"/>
        <source>Refresh the plugin list</source>
        <translation>Plugin-Liste aktualisieren</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="318"/>
        <source>Add a plugin manifest</source>
        <translation>Plugin-Manifest hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="319"/>
        <source>Enable the selected plugin</source>
        <translation>Ausgewähltes Plugin aktivieren</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="320"/>
        <source>Disable the selected plugin</source>
        <translation>Ausgewähltes Plugin deaktivieren</translation>
    </message>
</context>
<context>
    <name>Presence_Panel</name>
    <message>
        <location filename="../ui/presence_panel.py" line="101"/>
        <location filename="../ui/presence_panel.py" line="109"/>
        <location filename="../ui/presence_panel.py" line="118"/>
        <location filename="../ui/presence_panel.py" line="161"/>
        <source>Presence</source>
        <translation>Anwesenheit</translation>
    </message>
    <message>
        <location filename="../ui/presence_panel.py" line="102"/>
        <source>Open a shared project first.</source>
        <translation>Öffnen Sie zuerst ein geteiltes Projekt.</translation>
    </message>
    <message>
        <location filename="../ui/presence_panel.py" line="110"/>
        <source>Enter your member id to announce presence.</source>
        <translation>Geben Sie Ihre Mitglieds-ID ein, um Ihre Anwesenheit anzuzeigen.</translation>
    </message>
    <message>
        <location filename="../ui/presence_panel.py" line="164"/>
        <source>Members currently present in the shared project. Presence is ephemeral and is never saved into the project file.</source>
        <translation>Mitglieder, die gerade im geteilten Projekt anwesend sind. Die Anwesenheit ist flüchtig und wird nie in der Projektdatei gespeichert.</translation>
    </message>
    <message>
        <location filename="../ui/presence_panel.py" line="168"/>
        <location filename="../ui/presence_panel.py" line="169"/>
        <source>Your member id</source>
        <translation>Ihre Mitglieds-ID</translation>
    </message>
    <message>
        <location filename="../ui/presence_panel.py" line="170"/>
        <source>Join</source>
        <translation>Beitreten</translation>
    </message>
    <message>
        <location filename="../ui/presence_panel.py" line="171"/>
        <source>Announce your presence</source>
        <translation>Anwesenheit anzeigen</translation>
    </message>
    <message>
        <location filename="../ui/presence_panel.py" line="172"/>
        <source>Leave</source>
        <translation>Verlassen</translation>
    </message>
    <message>
        <location filename="../ui/presence_panel.py" line="173"/>
        <source>Clear your presence</source>
        <translation>Anwesenheit zurücksetzen</translation>
    </message>
    <message>
        <location filename="../ui/presence_panel.py" line="174"/>
        <source>Present members</source>
        <translation>Anwesende Mitglieder</translation>
    </message>
</context>
<context>
    <name>Prewarm_Indicator</name>
    <message>
        <location filename="../ui/prewarm_indicator.py" line="81"/>
        <source>Playback preparation progress</source>
        <extracomment>Emitted when the user cancels the pre-warm (wired to Stop by the shell).</extracomment>
        <translation>Fortschritt der Wiedergabevorbereitung</translation>
    </message>
    <message>
        <location filename="../ui/prewarm_indicator.py" line="82"/>
        <source>Preparing playback…</source>
        <translation>Wiedergabe wird vorbereitet…</translation>
    </message>
    <message>
        <location filename="../ui/prewarm_indicator.py" line="83"/>
        <source>Frames prepared</source>
        <translation>Vorbereitete Frames</translation>
    </message>
    <message>
        <location filename="../ui/prewarm_indicator.py" line="84"/>
        <source>Cancel</source>
        <translation>Abbrechen</translation>
    </message>
    <message>
        <location filename="../ui/prewarm_indicator.py" line="85"/>
        <location filename="../ui/prewarm_indicator.py" line="86"/>
        <source>Cancel playback preparation</source>
        <translation>Wiedergabevorbereitung abbrechen</translation>
    </message>
</context>
<context>
    <name>Procgen_Panel</name>
    <message>
        <location filename="../ui/procgen_panel.py" line="82"/>
        <location filename="../ui/procgen_panel.py" line="87"/>
        <location filename="../ui/procgen_panel.py" line="213"/>
        <location filename="../ui/procgen_panel.py" line="214"/>
        <source> px</source>
        <extracomment>Largest seed the spin box offers (a display range for the control; the engine accepts any int seed). 2**31 - 1 keeps the value in the Qt spin box&apos;s int range. ``(ops, label)`` — the host should dispatch the ``procgen`` op on the worker as one undoable grouped command (REQ-P8-UI-007/-009).</extracomment>
        <translation> px</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="156"/>
        <source>Running…</source>
        <translation>Wird ausgeführt…</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="158"/>
        <source>Done</source>
        <translation>Fertig</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="159"/>
        <source>Idle</source>
        <translation>Inaktiv</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="174"/>
        <source>Procedural Generation</source>
        <translation>Prozedurale Generierung</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="197"/>
        <source>Value noise</source>
        <translation>Value-Rauschen</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="198"/>
        <source>Gradient noise</source>
        <translation>Gradientenrauschen</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="199"/>
        <source>OpenSimplex noise</source>
        <translation>OpenSimplex-Rauschen</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="200"/>
        <source>Cellular automata</source>
        <translation>Zelluläre Automaten</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="201"/>
        <source>Dithered gradient</source>
        <translation>Farbverlauf mit Dithering</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="207"/>
        <source>Algorithm</source>
        <translation>Algorithmus</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="208"/>
        <source>Seed</source>
        <translation>Startwert</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="209"/>
        <source>Width</source>
        <translation>Breite</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="210"/>
        <source>Height</source>
        <translation>Höhe</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="211"/>
        <source>Frequency</source>
        <translation>Frequenz</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="212"/>
        <source>Octaves</source>
        <translation>Oktaven</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="215"/>
        <source>Generate</source>
        <translation>Generieren</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="217"/>
        <source>Procedural generation</source>
        <translation>Prozedurale Generierung</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="218"/>
        <source>Generation algorithm</source>
        <translation>Generierungsalgorithmus</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="219"/>
        <source>Random seed</source>
        <translation>Zufälliger Startwert</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="220"/>
        <source>Output width in pixels</source>
        <translation>Ausgabebreite in Pixeln</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="221"/>
        <source>Output height in pixels</source>
        <translation>Ausgabehöhe in Pixeln</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="222"/>
        <source>Noise base frequency</source>
        <translation>Basisfrequenz des Rauschens</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="223"/>
        <source>Noise octaves</source>
        <translation>Oktaven des Rauschens</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="224"/>
        <source>Generate content</source>
        <translation>Inhalt generieren</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="225"/>
        <source>Progress</source>
        <translation>Fortschritt</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="226"/>
        <source>Generation progress</source>
        <translation>Generierungsfortschritt</translation>
    </message>
</context>
<context>
    <name>Provider_Config_Dialog</name>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="258"/>
        <source>The OS keyring is unavailable; install the &apos;assistant_live&apos; extra to store an API key. The provider settings were saved.</source>
        <extracomment>Provider-kind identifiers. These double as the keyring service namespace segment (``pixelart-creator:assistant:{provider}``) and the adapter&apos;s ``provider`` arg, so the key stored here is the key the adapter loads. Module-local vocabulary (ADR-0001), not a numeric constant. The keyring account the single-user key is stored under (matches ``data/llm``&apos;s ``_DEFAULT_ACCOUNT`` so the adapter loads the same credential). :class:`QSettings` group + keys for the NON-SECRET configuration only. Sensible default endpoints per provider kind (the user may override).</extracomment>
        <translation>Der Schlüsselbund des Betriebssystems ist nicht verfügbar. Installieren Sie das Extra „assistant_live“, um einen API-Schlüssel zu speichern. Die Anbietereinstellungen wurden gespeichert.</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="269"/>
        <source>Could not store the API key: {0}</source>
        <translation>Der API-Schlüssel konnte nicht gespeichert werden: {0}</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="282"/>
        <source>Configure AI Assistant Provider</source>
        <translation>Anbieter des KI-Assistenten konfigurieren</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="283"/>
        <source>AI assistant provider configuration</source>
        <translation>Anbieterkonfiguration des KI-Assistenten</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="284"/>
        <source>OpenAI-compatible</source>
        <translation>OpenAI-kompatibel</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="285"/>
        <source>Anthropic (Claude)</source>
        <translation>Anthropic (Claude)</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="286"/>
        <location filename="../ui/provider_config_dialog.py" line="287"/>
        <source>Provider</source>
        <translation>Anbieter</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="288"/>
        <source>Endpoint URL</source>
        <translation>Endpunkt-URL</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="289"/>
        <source>Provider endpoint URL</source>
        <translation>Endpunkt-URL des Anbieters</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="290"/>
        <source>https://…</source>
        <translation>https://…</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="291"/>
        <source>Model</source>
        <translation>Modell</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="292"/>
        <source>Model name</source>
        <translation>Modellname</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="293"/>
        <source>e.g. gpt-4o-mini</source>
        <translation>z.&#xa0;B. gpt-4o-mini</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="294"/>
        <source>API key</source>
        <translation>API-Schlüssel</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="295"/>
        <source>API key (stored in the OS keyring)</source>
        <translation>API-Schlüssel (im Schlüsselbund des Betriebssystems gespeichert)</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="297"/>
        <source>Leave blank to keep the existing key</source>
        <translation>Leer lassen, um den vorhandenen Schlüssel beizubehalten</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="301"/>
        <source>The API key is stored only in your OS keyring — never in a project file or a log.</source>
        <translation>Der API-Schlüssel wird nur im Schlüsselbund Ihres Betriebssystems gespeichert – nie in einer Projektdatei oder einem Protokoll.</translation>
    </message>
</context>
<context>
    <name>Real_Size_Calibration_Dialog</name>
    <message>
        <location filename="../ui/real_size_preview_window.py" line="85"/>
        <source> mm</source>
        <extracomment>On-screen calibration bar length in device-independent px (a known ruler the user matches against a real ruler / credit card to derive the true DPI). Millimetres per inch (calibration converts a measured mm length to DPI).</extracomment>
        <translation> mm</translation>
    </message>
    <message>
        <location filename="../ui/real_size_preview_window.py" line="112"/>
        <source>Calibrate Real Size</source>
        <translation>Originalgröße kalibrieren</translation>
    </message>
    <message>
        <location filename="../ui/real_size_preview_window.py" line="115"/>
        <source>Hold a ruler against the bar below and enter its measured length so real size matches your screen.</source>
        <translation>Halten Sie ein Lineal an den Balken unten und geben Sie dessen gemessene Länge ein, damit die Originalgröße zu Ihrem Bildschirm passt.</translation>
    </message>
    <message>
        <location filename="../ui/real_size_preview_window.py" line="119"/>
        <source>Measured length</source>
        <translation>Gemessene Länge</translation>
    </message>
    <message>
        <location filename="../ui/real_size_preview_window.py" line="121"/>
        <source>Measured calibration bar length in millimetres</source>
        <translation>Gemessene Länge des Kalibrierungsbalkens in Millimetern</translation>
    </message>
    <message>
        <location filename="../ui/real_size_preview_window.py" line="123"/>
        <source>Calibration bar</source>
        <translation>Kalibrierungsbalken</translation>
    </message>
</context>
<context>
    <name>Real_Size_Preview_Window</name>
    <message>
        <location filename="../ui/real_size_preview_window.py" line="258"/>
        <source>calibrated</source>
        <extracomment>A user-calibrated DPI override (``None`` =&gt; use the queried physical DPI).</extracomment>
        <translation>kalibriert</translation>
    </message>
    <message>
        <location filename="../ui/real_size_preview_window.py" line="258"/>
        <source>screen</source>
        <translation>Bildschirm</translation>
    </message>
    <message>
        <location filename="../ui/real_size_preview_window.py" line="261"/>
        <source>Real size: {0:.0f} PPI ({1}), scale {2:.2f}×</source>
        <translation>Originalgröße: {0:.0f} PPI ({1}), Maßstab {2:.2f}×</translation>
    </message>
    <message>
        <location filename="../ui/real_size_preview_window.py" line="269"/>
        <source>Real-Size Preview</source>
        <translation>Vorschau in Originalgröße</translation>
    </message>
    <message>
        <location filename="../ui/real_size_preview_window.py" line="270"/>
        <source>Real-size preview</source>
        <translation>Vorschau in Originalgröße</translation>
    </message>
    <message>
        <location filename="../ui/real_size_preview_window.py" line="271"/>
        <source>Real-size document preview</source>
        <translation>Dokumentvorschau in Originalgröße</translation>
    </message>
    <message>
        <location filename="../ui/real_size_preview_window.py" line="272"/>
        <source>Calibrate…</source>
        <translation>Kalibrieren…</translation>
    </message>
</context>
<context>
    <name>Realtime_Client</name>
    <message>
        <location filename="../ui/realtime_worker.py" line="255"/>
        <source>no real-time transport configured</source>
        <extracomment>Builds a fresh :class:`TransportPort` on connect, called **on the worker thread**. Injectable so a test (or the out-of-CI WebSocket path) swaps the loopback transport with no UI change — the port is the provider-agnostic seam (REQ-P10-DATA-007). Poll cadence, seconds — how often the worker drains inbound frames when idle. A presentation-loop timing (not a domain tuning value, so module-local): outbound sends wake the loop immediately via the queue, so this only bounds inbound latency. Bounded wait for the worker thread to join on teardown, ms (presentation-only timing, mirrors ``cloud_worker._CLOUD_SHUTDOWN_WAIT_MS``). Past this the daemon backstop guarantees the thread cannot block interpreter exit. Sentinel pushed to the outbound queue to wake a blocking ``get`` on stop. ``(document_id, raw_frame_bytes)`` — one inbound, transport-validated framed message; the consumer routes it with ``sync_protocol.decode_message``. ``(connected,)`` — the worker joined (``True``) the document&apos;s relay. ``(kind,)`` — the worker hit a transport error (surfaced, never a crash); the payload is a ``FailureKind`` value, translated on the GUI thread. emitted once when the worker loop has fully exited (thread is ending). ``(document_id, raw_frame_bytes)`` — one inbound framed message (GUI thread). ``(connected,)`` — the real-time connection state changed. ``(message, is_failure)`` — a transport error occurred (surfaced to the user). ``is_failure`` is ``True`` for a failure sentence and ``False`` for a reason that is not one (no transport configured); the status bar frames the two differently.</extracomment>
        <translation>kein Echtzeit-Transport konfiguriert</translation>
    </message>
</context>
<context>
    <name>Recovery_Prompt</name>
    <message>
        <location filename="../ui/recovery_prompt.py" line="74"/>
        <source>Recover Unsaved Work</source>
        <translation>Nicht gespeicherte Arbeit wiederherstellen</translation>
    </message>
    <message>
        <location filename="../ui/recovery_prompt.py" line="77"/>
        <source>Unsaved work from a previous session was found. Recover it into a new tab? Your last explicit save is not affected.</source>
        <translation>Nicht gespeicherte Arbeit aus einer früheren Sitzung wurde gefunden. Möchten Sie sie in einem neuen Tab wiederherstellen? Ihre zuletzt manuell gespeicherte Fassung bleibt unverändert.</translation>
    </message>
    <message>
        <location filename="../ui/recovery_prompt.py" line="81"/>
        <source>Recover</source>
        <translation>Wiederherstellen</translation>
    </message>
    <message>
        <location filename="../ui/recovery_prompt.py" line="82"/>
        <source>Discard</source>
        <translation>Verwerfen</translation>
    </message>
    <message>
        <location filename="../ui/recovery_prompt.py" line="83"/>
        <source>Recover unsaved work</source>
        <translation>Nicht gespeicherte Arbeit wiederherstellen</translation>
    </message>
    <message>
        <location filename="../ui/recovery_prompt.py" line="84"/>
        <source>Discard unsaved work</source>
        <translation>Nicht gespeicherte Arbeit verwerfen</translation>
    </message>
</context>
<context>
    <name>Reference_Board</name>
    <message>
        <source>Reference board full</source>
        <extracomment>Emitted with the picked RGBA tuple when a plain wheel notch travels the shared Favourites cursor (REQ-IS-UI-008, D-16). The board never touches the document/buffers/undo stack (REQ-P9-UI-010); this only sets the app-wide active colour/palette state, same as every other surface. The persisted Favourites model bound via :meth:`set_favourites_model` (D-16); ``None`` until the shell binds one.</extracomment>
        <translation type="vanished">Referenzboard voll</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/reference_board.py" line="322"/>
        <source>The board already holds the maximum of %n images.</source>
        <translation>
            <numerusform>Das Board enthält bereits die Höchstzahl von %n Bild.</numerusform>
            <numerusform>Das Board enthält bereits die Höchstzahl von %n Bildern.</numerusform>
        </translation>
    </message>
    <message>
        <source>Cannot load image</source>
        <translation type="vanished">Bild kann nicht geladen werden</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="333"/>
        <source>The file could not be read as an image: {0}</source>
        <translation>Die Datei konnte nicht als Bild gelesen werden: {0}</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="404"/>
        <source>Save Reference Board</source>
        <translation>Referenzboard speichern</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="406"/>
        <location filename="../ui/reference_board.py" line="426"/>
        <source>Reference board (*.pixboard)</source>
        <translation>Referenzboard (*.pixboard)</translation>
    </message>
    <message>
        <source>Save failed</source>
        <translation type="vanished">Speichern fehlgeschlagen</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="424"/>
        <source>Open Reference Board</source>
        <translation>Referenzboard öffnen</translation>
    </message>
    <message>
        <source>Open failed</source>
        <translation type="vanished">Öffnen fehlgeschlagen</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="320"/>
        <source>Reference Board Full</source>
        <extracomment>Emitted with the picked RGBA tuple when a plain wheel notch travels the shared Favourites cursor (REQ-IS-UI-008, D-16). The board never touches the document/buffers/undo stack (REQ-P9-UI-010); this only sets the app-wide active colour/palette state, same as every other surface. The persisted Favourites model bound via :meth:`set_favourites_model` (D-16); ``None`` until the shell binds one.</extracomment>
        <translation>Referenzboard voll</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="332"/>
        <source>Cannot Load Image</source>
        <translation>Bild kann nicht geladen werden</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="415"/>
        <source>Save Failed</source>
        <translation>Speichern fehlgeschlagen</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="436"/>
        <source>Open Failed</source>
        <translation>Öffnen fehlgeschlagen</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="447"/>
        <source>Add Reference Image</source>
        <translation>Referenzbild hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="449"/>
        <source>Images (*.png *.jpg *.jpeg *.bmp *.gif)</source>
        <translation>Bilder (*.png *.jpg *.jpeg *.bmp *.gif)</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="515"/>
        <source>Reference Board</source>
        <translation>Referenzboard</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="516"/>
        <source>Reference board</source>
        <translation>Referenzboard</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="517"/>
        <source>Reference board canvas</source>
        <translation>Arbeitsfläche des Referenzboards</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="518"/>
        <source>Add Image…</source>
        <translation>Bild hinzufügen…</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="519"/>
        <source>Save…</source>
        <translation>Speichern…</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="520"/>
        <source>Open…</source>
        <translation>Öffnen…</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="521"/>
        <source>Always on Top</source>
        <translation>Immer im Vordergrund</translation>
    </message>
</context>
<context>
    <name>Reference_Item</name>
    <message>
        <location filename="../ui/reference_board.py" line="247"/>
        <source>Raise</source>
        <extracomment>Per-wheel-notch board zoom step. Corner grab-handle edge, in item-local px (REQ-P9-UI-006 resize gesture). No matching UI-metric constant exists in ``logic/constants.py`` today (gap reported in this task&apos;s EXIT_STATUS); this module already keeps its own UI-only metrics locally (see ``_BOARD_ZOOM_STEP`` above), so the same convention is followed here rather than inlining a literal (S12). Minimum absolute scale factor a corner-drag resize may reach (guards against a degenerate/zero-size or inverted reference item). Opposite-corner anchor used while resizing (the anchor stays fixed).</extracomment>
        <translation>Nach vorne</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="250"/>
        <source>Lower</source>
        <translation>Nach hinten</translation>
    </message>
</context>
<context>
    <name>RotSprite_Dialog</name>
    <message>
        <location filename="../ui/rotsprite_dialog.py" line="93"/>
        <source>No preview</source>
        <extracomment>Angle input bounds, degrees (a full turn either way; not a domain tuning value). Preview label edge, px (presentation-only sizing). Renders a preview :class:`QImage` for a candidate angle (or ``None``).</extracomment>
        <translation>Keine Vorschau</translation>
    </message>
    <message>
        <location filename="../ui/rotsprite_dialog.py" line="106"/>
        <source>Rotate (RotSprite)</source>
        <translation>Drehen (RotSprite)</translation>
    </message>
    <message>
        <location filename="../ui/rotsprite_dialog.py" line="107"/>
        <source>RotSprite rotation dialog</source>
        <translation>RotSprite-Drehdialog</translation>
    </message>
    <message>
        <location filename="../ui/rotsprite_dialog.py" line="108"/>
        <source>Rotation angle in degrees</source>
        <translation>Drehwinkel in Grad</translation>
    </message>
    <message>
        <location filename="../ui/rotsprite_dialog.py" line="109"/>
        <source>Rotation preview</source>
        <translation>Drehvorschau</translation>
    </message>
    <message>
        <location filename="../ui/rotsprite_dialog.py" line="110"/>
        <source>Angle (deg)</source>
        <translation>Winkel (°)</translation>
    </message>
</context>
<context>
    <name>Ruler_Strip</name>
    <message>
        <location filename="../ui/guides_rulers_overlay.py" line="347"/>
        <source>Horizontal ruler</source>
        <extracomment>z-order in the aid band, just below the grid overlays so guides read under grids. Ruler strip thickness in device-independent px (presentation sizing). Default overlay/ruler colours (overridden by the theme&apos;s role colours, 025). Emitted ``(orientation, doc_position)`` when a guide is dragged out.</extracomment>
        <translation>Horizontales Lineal</translation>
    </message>
    <message>
        <location filename="../ui/guides_rulers_overlay.py" line="349"/>
        <source>Drag down to create a horizontal guide</source>
        <translation>Nach unten ziehen, um eine horizontale Hilfslinie zu erstellen</translation>
    </message>
    <message>
        <location filename="../ui/guides_rulers_overlay.py" line="352"/>
        <source>Vertical ruler</source>
        <translation>Vertikales Lineal</translation>
    </message>
    <message>
        <location filename="../ui/guides_rulers_overlay.py" line="354"/>
        <source>Drag right to create a vertical guide</source>
        <translation>Nach rechts ziehen, um eine vertikale Hilfslinie zu erstellen</translation>
    </message>
</context>
<context>
    <name>Scale_Dialog</name>
    <message>
        <location filename="../ui/transform_dialog.py" line="111"/>
        <source>Scale Canvas</source>
        <translation>Arbeitsfläche skalieren</translation>
    </message>
    <message>
        <location filename="../ui/transform_dialog.py" line="112"/>
        <source>Scale canvas dialog</source>
        <translation>Dialog zum Skalieren der Arbeitsfläche</translation>
    </message>
    <message>
        <location filename="../ui/transform_dialog.py" line="113"/>
        <source>Scale factor</source>
        <translation>Skalierungsfaktor</translation>
    </message>
    <message>
        <location filename="../ui/transform_dialog.py" line="114"/>
        <source>Target width in pixels</source>
        <translation>Zielbreite in Pixeln</translation>
    </message>
    <message>
        <location filename="../ui/transform_dialog.py" line="115"/>
        <source>Target height in pixels</source>
        <translation>Zielhöhe in Pixeln</translation>
    </message>
    <message>
        <location filename="../ui/transform_dialog.py" line="116"/>
        <source>Factor</source>
        <translation>Faktor</translation>
    </message>
    <message>
        <location filename="../ui/transform_dialog.py" line="117"/>
        <source>Width (px)</source>
        <translation>Breite (px)</translation>
    </message>
    <message>
        <location filename="../ui/transform_dialog.py" line="118"/>
        <source>Height (px)</source>
        <translation>Höhe (px)</translation>
    </message>
</context>
<context>
    <name>Script_Runner_Panel</name>
    <message>
        <location filename="../ui/script_runner_panel.py" line="114"/>
        <source>Running…</source>
        <extracomment>A compact, copy-pasteable example so the empty editor is self-documenting. ``(ops, label)`` — the host should dispatch these DSL ops on the worker as one undoable grouped command (REQ-P8-UI-004/-009).</extracomment>
        <translation>Wird ausgeführt…</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="116"/>
        <source>Done</source>
        <translation>Fertig</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="117"/>
        <source>Idle</source>
        <translation>Inaktiv</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="134"/>
        <source>Invalid JSON: %1</source>
        <translation>Ungültiges JSON: %1</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="141"/>
        <source>A script must be a JSON array of steps.</source>
        <translation>Ein Skript muss ein JSON-Array aus Schritten sein.</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="146"/>
        <source>Each step needs a &apos;name&apos; and optional &apos;params&apos;/&apos;seed&apos;.</source>
        <translation>Jeder Schritt benötigt „name“ sowie optional „params“ und „seed“.</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="152"/>
        <source>Step &apos;name&apos; must be a string.</source>
        <translation>Der „name“ eines Schritts muss eine Zeichenfolge sein.</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="154"/>
        <source>Step &apos;params&apos; must be an object.</source>
        <translation>Die „params“ eines Schritts müssen ein Objekt sein.</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="165"/>
        <source>Script Error</source>
        <translation>Skriptfehler</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="169"/>
        <location filename="../ui/script_runner_panel.py" line="191"/>
        <source>Run Script</source>
        <translation>Skript ausführen</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="190"/>
        <source>DSL script (JSON list of steps):</source>
        <translation>DSL-Skript (JSON-Liste von Schritten):</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="192"/>
        <source>Script runner</source>
        <translation>Skriptausführung</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="193"/>
        <source>Script source</source>
        <translation>Skriptquelltext</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="194"/>
        <source>Run the script</source>
        <translation>Skript ausführen</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="195"/>
        <source>Progress</source>
        <translation>Fortschritt</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="196"/>
        <source>Script run progress</source>
        <translation>Fortschritt der Skriptausführung</translation>
    </message>
</context>
<context>
    <name>Shade_Ramp_Picker</name>
    <message>
        <location filename="../ui/shade_ramp_picker.py" line="150"/>
        <source>Shade Ramps</source>
        <extracomment>Edge of a ramp swatch button, px (presentation-only sizing). Emitted with an RGBA tuple when a ramp swatch is activated. Emitted with a list of RGBA colours when a whole ramp is added.</extracomment>
        <translation>Schattierungsverläufe</translation>
    </message>
    <message>
        <location filename="../ui/shade_ramp_picker.py" line="151"/>
        <source>Shade ramp picker</source>
        <translation>Auswahl der Schattierungsverläufe</translation>
    </message>
    <message>
        <location filename="../ui/shade_ramp_picker.py" line="152"/>
        <source>Shades (toward black)</source>
        <translation>Schattierungen (Richtung Schwarz)</translation>
    </message>
    <message>
        <location filename="../ui/shade_ramp_picker.py" line="153"/>
        <source>Tints (toward white)</source>
        <translation>Tönungen (Richtung Weiß)</translation>
    </message>
    <message>
        <location filename="../ui/shade_ramp_picker.py" line="154"/>
        <source>Tones (toward grey)</source>
        <translation>Abtönungen (Richtung Grau)</translation>
    </message>
    <message>
        <location filename="../ui/shade_ramp_picker.py" line="156"/>
        <source>Add to Palette</source>
        <translation>Zur Palette hinzufügen</translation>
    </message>
</context>
<context>
    <name>Shared_Projects_Panel</name>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="144"/>
        <location filename="../ui/shared_projects_panel.py" line="151"/>
        <location filename="../ui/shared_projects_panel.py" line="183"/>
        <location filename="../ui/shared_projects_panel.py" line="190"/>
        <location filename="../ui/shared_projects_panel.py" line="199"/>
        <source>Shared Project</source>
        <extracomment>Fixed display order for the role combo (a stable subset of the module-local :data:`MEMBER_ROLES` vocabulary; presentation ordering, not a domain value). The roster being edited before it is committed via Share/Update.</extracomment>
        <translation>Geteiltes Projekt</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="145"/>
        <source>Member %1 is already in the roster.</source>
        <translation>Mitglied %1 ist bereits in der Mitgliederliste.</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/shared_projects_panel.py" line="153"/>
        <source>A shared project may have at most %n members.</source>
        <translation>
            <numerusform>Ein geteiltes Projekt darf höchstens %n Mitglied haben.</numerusform>
            <numerusform>Ein geteiltes Projekt darf höchstens %n Mitglieder haben.</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="184"/>
        <source>Enter a shared-project name first.</source>
        <translation>Geben Sie zuerst einen Namen für das geteilte Projekt ein.</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="191"/>
        <source>Add at least one member before sharing.</source>
        <translation>Fügen Sie mindestens ein Mitglied hinzu, bevor Sie das Projekt teilen.</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="245"/>
        <source>Owner</source>
        <translation>Besitzer</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="246"/>
        <source>Editor</source>
        <translation>Bearbeiter</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="247"/>
        <source>Viewer</source>
        <translation>Betrachter</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="252"/>
        <source>Shared projects</source>
        <translation>Geteilte Projekte</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="253"/>
        <source>Shared-project name:</source>
        <translation>Name des geteilten Projekts:</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="254"/>
        <source>e.g. team-sprite</source>
        <translation>z.&#xa0;B. team-sprite</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="255"/>
        <source>Shared-project name</source>
        <translation>Name des geteilten Projekts</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="256"/>
        <location filename="../ui/shared_projects_panel.py" line="257"/>
        <source>Member id to invite</source>
        <translation>Mitglieds-ID zum Einladen</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="258"/>
        <source>Member role</source>
        <translation>Rolle des Mitglieds</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="261"/>
        <source>Add Member</source>
        <translation>Mitglied hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="262"/>
        <source>Add member to roster</source>
        <translation>Mitglied zur Mitgliederliste hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="263"/>
        <source>Roster to share</source>
        <translation>Mitgliederliste zum Teilen</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="264"/>
        <source>Current members</source>
        <translation>Aktuelle Mitglieder</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="265"/>
        <source>Remove</source>
        <translation>Entfernen</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="266"/>
        <source>Remove selected member</source>
        <translation>Ausgewähltes Mitglied entfernen</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="267"/>
        <source>Share / Update</source>
        <translation>Teilen / Aktualisieren</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="268"/>
        <source>Share or update the project</source>
        <translation>Projekt teilen oder aktualisieren</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="269"/>
        <source>Member</source>
        <translation>Mitglied</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="269"/>
        <source>Role</source>
        <translation>Rolle</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="272"/>
        <source>Editable member roster</source>
        <translation>Bearbeitbare Mitgliederliste</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="273"/>
        <source>Shared member list</source>
        <translation>Mitgliederliste des geteilten Projekts</translation>
    </message>
</context>
<context>
    <name>Symmetry_Panel</name>
    <message>
        <location filename="../ui/symmetry_panel.py" line="158"/>
        <source>Off</source>
        <extracomment>Emitted with the newly selected :class:`SymmetryAxis`. Emitted with the mirror centre as ``Optional[Tuple[int, int]]`` once the user edits a position spinbox (``None`` = unset, ``mirror`` defaults to the canvas centre itself, CL-9). Never emitted from programmatic :meth:`set_canvas_size` calls, so a resize alone never fabricates a user-authored position. Axis order shown in the combo (value stored in the item&apos;s user data).</extracomment>
        <translation>Aus</translation>
    </message>
    <message>
        <location filename="../ui/symmetry_panel.py" line="159"/>
        <source>Vertical</source>
        <translation>Vertikal</translation>
    </message>
    <message>
        <location filename="../ui/symmetry_panel.py" line="160"/>
        <source>Horizontal</source>
        <translation>Horizontal</translation>
    </message>
    <message>
        <location filename="../ui/symmetry_panel.py" line="161"/>
        <source>Both</source>
        <translation>Beide</translation>
    </message>
    <message>
        <location filename="../ui/symmetry_panel.py" line="162"/>
        <source>Diagonal</source>
        <translation>Diagonal</translation>
    </message>
    <message>
        <location filename="../ui/symmetry_panel.py" line="166"/>
        <source>Symmetry</source>
        <translation>Symmetrie</translation>
    </message>
    <message>
        <location filename="../ui/symmetry_panel.py" line="167"/>
        <source>Axis position</source>
        <translation>Achsenposition</translation>
    </message>
    <message>
        <location filename="../ui/symmetry_panel.py" line="168"/>
        <source>X</source>
        <translation>X</translation>
    </message>
    <message>
        <location filename="../ui/symmetry_panel.py" line="169"/>
        <source>Y</source>
        <translation>Y</translation>
    </message>
    <message>
        <location filename="../ui/symmetry_panel.py" line="170"/>
        <source>Reset to centre</source>
        <translation>Auf Mitte zurücksetzen</translation>
    </message>
    <message>
        <location filename="../ui/symmetry_panel.py" line="171"/>
        <source>Symmetry axis panel</source>
        <translation>Bedienfeld der Symmetrieachse</translation>
    </message>
    <message>
        <location filename="../ui/symmetry_panel.py" line="172"/>
        <source>Symmetry axis</source>
        <translation>Symmetrieachse</translation>
    </message>
    <message>
        <location filename="../ui/symmetry_panel.py" line="173"/>
        <source>Symmetry axis position X</source>
        <translation>Position X der Symmetrieachse</translation>
    </message>
    <message>
        <location filename="../ui/symmetry_panel.py" line="174"/>
        <source>Symmetry axis position Y</source>
        <translation>Position Y der Symmetrieachse</translation>
    </message>
    <message>
        <location filename="../ui/symmetry_panel.py" line="176"/>
        <source>Reset symmetry axis position to centre</source>
        <translation>Position der Symmetrieachse auf die Mitte zurücksetzen</translation>
    </message>
</context>
<context>
    <name>Tag_Dialog</name>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="150"/>
        <location filename="../ui/frame_tags_panel.py" line="192"/>
        <source>Tag colour</source>
        <translation>Tag-Farbe</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="179"/>
        <source>Frame Tag</source>
        <translation>Frame-Tag</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="180"/>
        <source>Name</source>
        <translation>Name</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="181"/>
        <source>From frame</source>
        <translation>Von Frame</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="182"/>
        <source>To frame</source>
        <translation>Bis Frame</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="183"/>
        <source>Mode</source>
        <translation>Modus</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="184"/>
        <source>Repeat (0 = infinite)</source>
        <translation>Wiederholungen (0 = endlos)</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="185"/>
        <source>Colour</source>
        <translation>Farbe</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="186"/>
        <source>Tag name</source>
        <translation>Tag-Name</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="187"/>
        <source>Tag start frame</source>
        <translation>Start-Frame des Tags</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="188"/>
        <source>Tag end frame</source>
        <translation>End-Frame des Tags</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="189"/>
        <source>Tag playback mode</source>
        <translation>Wiedergabemodus des Tags</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="190"/>
        <source>Tag repeat count</source>
        <translation>Wiederholungsanzahl des Tags</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="191"/>
        <source>Colour…</source>
        <translation>Farbe…</translation>
    </message>
</context>
<context>
    <name>Tile_Edit_Dialog</name>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="193"/>
        <source>Edit Tile</source>
        <translation>Tile bearbeiten</translation>
    </message>
</context>
<context>
    <name>Tilemap_Canvas</name>
    <message>
        <location filename="../ui/tilemap_canvas.py" line="734"/>
        <source>Auto-tile</source>
        <extracomment>Initial scene window (px) for a fresh infinite map; grows to include stamps. Edge (px) of one checker square drawn behind the map (presentation-only). Platform name Qt reports with no windowing system (keep the raster viewport). MiB budget of the chunk pixmap LRU (D1). A 16x16 chunk at 16 px tiles is a 256x256 RGBA pixmap (~256 KiB), so ~128 MiB keeps a large working set resident while staying bounded on an infinite / fully filled map. Presentation/resource sizing (like frame_cache&apos;s budget), so it lives here in ui/, not logic/constants. Max cold chunks rendered *inline* per paint before the rest stream off-thread (D4). A cold chunk is ~0.84 ms (measured), so a handful stays well under the 16 ms budget and keeps a stamp / small pan instant; a full cold viewport streams. Bounded wait (ms) for an in-flight off-thread chunk render to finish on rebind / window close before the pool is torn down (mirrors canvas_scene&apos;s shutdown wait). Emitted after a layer&apos;s auto-tile mode changes (drives the panel checkbox). Emitted when a stamp/fill is refused because the tilemap has no tileset bound yet (CI-red field defect, 2026-08-24: the original FIX 5 routed this refusal through a blocking ``QMessageBox.warning``, which hangs a headless parallel worker with nothing to dismiss it). Follows the ``Canvas_View.lockedLayerEditRejected`` precedent exactly -- a signal the shell surfaces non-blockingly, never a modal, for a refusal reachable from a plain mouse gesture. Emitted when a stamp/fill is refused because no tile is selected as the active brush (a tileset IS bound; the brush gid is 0). Kept distinct from ``noTilesetBoundRejected`` so the shell shows the honest message for each case, exactly as the two ``_warn_no_active_brush`` branches already did. Emitted with the picked RGBA tuple when a plain wheel notch / an unmodified middle click travels the shared Favourites cursor (REQ-IS-UI-008/-012). Mirrors ``Canvas_View.colorPicked`` — the tilemap has no colour of its own to paint with, but the app-wide active colour/palette state is shared across every surface. A middle press awaiting the click/drag verdict — see ``Canvas_View._middle_pending`` (REQ-IS-UI-011); same behaviour here. The persisted Favourites model bound via :meth:`set_favourites_model` ``None`` until the shell binds one.</extracomment>
        <translation>Auto-Tile</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_canvas.py" line="997"/>
        <source>Stamp</source>
        <translation>Stempeln</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_canvas.py" line="1003"/>
        <source>Stamp Tile</source>
        <translation>Tile stempeln</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_canvas.py" line="1013"/>
        <source>Erase</source>
        <translation>Radieren</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_canvas.py" line="1019"/>
        <source>Erase Tile</source>
        <translation>Tile radieren</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_canvas.py" line="1038"/>
        <source>Fill</source>
        <translation>Füllen</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_canvas.py" line="1044"/>
        <source>Fill Rectangle</source>
        <translation>Rechteck füllen</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_canvas.py" line="1102"/>
        <source>Tilemap canvas</source>
        <translation>Tilemap-Arbeitsfläche</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_canvas.py" line="1105"/>
        <source>Tilemap: left-click to stamp/erase/fill, middle-drag to pan, H/V flip, R rotate</source>
        <translation>Tilemap: Linksklick zum Stempeln/Radieren/Füllen, Ziehen mit der mittleren Maustaste zum Verschieben, H/V zum Spiegeln, R zum Drehen</translation>
    </message>
</context>
<context>
    <name>Tilemap_Layer_Panel</name>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="175"/>
        <source>Layer %1</source>
        <extracomment>Emitted with the active layer index (view state, no undo). Emitted when the auto-tile checkbox is toggled (canvas builds the ruleset).</extracomment>
        <translation>Ebene %1</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="180"/>
        <location filename="../ui/tilemap_layer_panel.py" line="186"/>
        <location filename="../ui/tilemap_layer_panel.py" line="297"/>
        <source>Add Layer</source>
        <translation>Ebene hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="197"/>
        <location filename="../ui/tilemap_layer_panel.py" line="203"/>
        <location filename="../ui/tilemap_layer_panel.py" line="298"/>
        <source>Remove Layer</source>
        <translation>Ebene entfernen</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="236"/>
        <location filename="../ui/tilemap_layer_panel.py" line="242"/>
        <source>Reorder Layer</source>
        <translation>Ebene umordnen</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="259"/>
        <source>Layer Visibility</source>
        <translation>Ebenensichtbarkeit</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="265"/>
        <source>Toggle Layer Visibility</source>
        <translation>Ebenensichtbarkeit umschalten</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="291"/>
        <source>Tilemap layers panel</source>
        <translation>Bedienfeld für Tilemap-Ebenen</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="292"/>
        <source>Layer actions</source>
        <translation>Ebenenaktionen</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="293"/>
        <source>Tilemap layers</source>
        <translation>Tilemap-Ebenen</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="295"/>
        <source>Ordered map layers; tick to show/hide, top layer first</source>
        <translation>Geordnete Map-Ebenen; zum Ein- oder Ausblenden anhaken, oberste Ebene zuerst</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="299"/>
        <source>Move Up</source>
        <translation>Nach oben</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="300"/>
        <source>Move Down</source>
        <translation>Nach unten</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="301"/>
        <source>Auto-tile (Blob-47)</source>
        <translation>Auto-Tile (Blob-47)</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="303"/>
        <source>Resolve tile edges automatically from neighbours</source>
        <translation>Tile-Kanten automatisch anhand der Nachbarn bestimmen</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="305"/>
        <source>Auto-tile toggle</source>
        <translation>Auto-Tile umschalten</translation>
    </message>
</context>
<context>
    <name>Tileset_Editor_Panel</name>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="218"/>
        <location filename="../ui/tileset_editor_panel.py" line="429"/>
        <location filename="../ui/tileset_editor_panel.py" line="437"/>
        <source>Tile width</source>
        <extracomment>Emitted with the selected tile&apos;s **global gid** (view state, no undo).</extracomment>
        <translation>Tile-Breite</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="221"/>
        <location filename="../ui/tileset_editor_panel.py" line="430"/>
        <location filename="../ui/tileset_editor_panel.py" line="438"/>
        <source>Tile height</source>
        <translation>Tile-Höhe</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="224"/>
        <location filename="../ui/tileset_editor_panel.py" line="439"/>
        <source>Tile margin</source>
        <translation>Tile-Rand</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="227"/>
        <location filename="../ui/tileset_editor_panel.py" line="440"/>
        <source>Tile spacing</source>
        <translation>Tile-Abstand</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="318"/>
        <source>Tile %1</source>
        <translation>Tile %1</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="371"/>
        <location filename="../ui/tileset_editor_panel.py" line="377"/>
        <source>Re-slice Tileset</source>
        <translation>Tileset neu aufteilen</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="395"/>
        <location filename="../ui/tileset_editor_panel.py" line="401"/>
        <source>Edit Tile</source>
        <translation>Tile bearbeiten</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="428"/>
        <source>Tileset editor panel</source>
        <translation>Bedienfeld des Tileset-Editors</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="431"/>
        <source>Margin</source>
        <translation>Rand</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="432"/>
        <source>Spacing</source>
        <translation>Abstand</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="433"/>
        <location filename="../ui/tileset_editor_panel.py" line="434"/>
        <location filename="../ui/tileset_editor_panel.py" line="435"/>
        <location filename="../ui/tileset_editor_panel.py" line="436"/>
        <source> px</source>
        <translation> px</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="441"/>
        <source>Re-slice</source>
        <translation>Neu aufteilen</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="442"/>
        <source>Re-slice the source image</source>
        <translation>Das Quellbild neu aufteilen</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="443"/>
        <source>Re-slice tileset</source>
        <translation>Tileset neu aufteilen</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="444"/>
        <source>Edit Tile…</source>
        <translation>Tile bearbeiten…</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="445"/>
        <source>Paint into the selected source tile</source>
        <translation>In das ausgewählte Quell-Tile malen</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="446"/>
        <source>Edit selected tile</source>
        <translation>Ausgewähltes Tile bearbeiten</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="447"/>
        <source>Tileset tiles</source>
        <translation>Tiles des Tilesets</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="449"/>
        <source>Sliced tiles in row-major order; click to select for stamping</source>
        <translation>Aufgeteilte Tiles in zeilenweiser Reihenfolge; zum Auswählen für das Stempeln anklicken</translation>
    </message>
</context>
<context>
    <name>Timelapse_Controls</name>
    <message numerus="yes">
        <location filename="../ui/timelapse_controls.py" line="459"/>
        <source>%n frame(s) were dropped because the edits they recorded were undone and replaced.</source>
        <extracomment>A Document -&gt; RGBA ``ndarray`` renderer (e.g. wrapping ``blend.composite_stack``), injected by the host rather than authored here (S11 — no domain/composite maths in this widget). Returns the currently active document for a bound ``QUndoStack`` (S11 — this widget reads it, it never derives it). Emitted with the current frame count after a record / load / reset. Emitted with one reconstructed RGBA ``ndarray`` per displayed frame, whichever substrate served it (in-session or a loaded payload). Emitted ``True`` while document edits must be refused (playing or paused mid-sequence), ``False`` once playback stops or completes. Emitted with the number of frames dropped by a discarded branch (REQ-P9-UI-021), once per occurrence. The per-recording identity half (REQ-P9-LOGIC-022; plan §10.1) — one :mod:`secrets` draw, minted once per recording (here, and again on every :meth:`reset`). Never an adversarial-strength token (``TIMELAPSE_RECORDING_ID_BYTES``&apos; own docstring): it only has to not collide, and it is paid for on every frame. The monotone ordinal half — only ever ``+= 1``, never reset, rewound, or derived from ``len(session.frames)``: every rewrite path rebuilds the frames *tuple*, and a counter living inside it would rewind with it (plan §10.1). The plain-function slot connected to the bound stack&apos;s ``indexChanged``: kept so :meth:`bind_undo_stack` can disconnect exactly it. It reaches this widget only through a weak reference, so the stack never holds a bound method of this widget (a bound method connected to a stack the widget does not own is a teardown hazard; a plain function is the measured-safe shape). The id of the document this session was recorded against (REQ-P9-UI-020) — ``None`` until the first frame is recorded. The id of the document currently bound (the active tab). stack index -&gt; the FrameId minted the last time that index was reached forward (plan §10.2). On every forward index change to ``i``, every entry with key ``&gt;= i`` is evicted **before** any new mint — an event-time observation, exact because nothing has been reused yet, never a resolution-time inference from a count. Its value set is both the surviving-identity set passed to :func:`~pixelart_creator.logic.timelapse.drop_discarded` and the live HISTORY extent handed to :class:`~pixelart_creator.ui.timelapse_playback.History_Document_Provider`. Set by :meth:`load_reopened_recording` when reviewing a loaded, cross-session payload rather than the live in-session history. ``True`` only while this widget is itself driving the bound ``QUndoStack`` through a provider (a historical render or a save&apos;s payload snapshot pass) — every ``indexChanged`` this causes is this widget&apos;s own bookkeeping, never a user commit, and must not be recorded or misread as a discard boundary (D1 fix; see ``_render_all``/``_build_payload_tables``).</extracomment>
        <translation>
            <numerusform>%n Frame wurde verworfen, weil die darin aufgezeichneten Änderungen rückgängig gemacht und ersetzt wurden.</numerusform>
            <numerusform>%n Frames wurden verworfen, weil die darin aufgezeichneten Änderungen rückgängig gemacht und ersetzt wurden.</numerusform>
        </translation>
    </message>
    <message>
        <source>Recording stopped</source>
        <translation type="vanished">Aufnahme beendet</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="495"/>
        <source>Recording was stopped because it reached the maximum number of frames. The frames already recorded are kept. Save this recording, or reset it to start a new one.</source>
        <translation>Die Aufnahme wurde beendet, weil die maximale Anzahl an Frames erreicht wurde. Die bereits aufgenommenen Frames bleiben erhalten. Speichern Sie diese Aufnahme oder setzen Sie sie zurück, um eine neue zu beginnen.</translation>
    </message>
    <message>
        <source>Different document</source>
        <translation type="vanished">Anderes Dokument</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="569"/>
        <source>This recording belongs to a different document. Switch to that document to resume it, or reset first to start a new one here.</source>
        <translation>Diese Aufnahme gehört zu einem anderen Dokument. Wechseln Sie zu diesem Dokument, um sie fortzusetzen, oder setzen Sie zuerst zurück, um hier eine neue zu beginnen.</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="586"/>
        <source>Save Timelapse</source>
        <translation>Zeitraffer speichern</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="588"/>
        <location filename="../ui/timelapse_controls.py" line="702"/>
        <source>Timelapse (*.pixtimelapse)</source>
        <translation>Zeitraffer (*.pixtimelapse)</translation>
    </message>
    <message>
        <source>Save failed</source>
        <translation type="vanished">Speichern fehlgeschlagen</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="599"/>
        <source>This recording could not be saved because a recorded state could not be reconstructed from the current history.</source>
        <translation>Diese Aufnahme konnte nicht gespeichert werden, weil ein aufgezeichneter Zustand aus dem aktuellen Verlauf nicht rekonstruiert werden konnte.</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="617"/>
        <source>This recording was not saved because it is too large. Nothing was written. Discard some frames and try again.</source>
        <translation>Diese Aufnahme wurde nicht gespeichert, da sie zu groß ist. Es wurde nichts geschrieben. Verwerfen Sie einige Frames und versuchen Sie es erneut.</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="634"/>
        <source>This recording could not be saved. The file could not be written, or its data could not be encoded.</source>
        <translation>Diese Aufnahme konnte nicht gespeichert werden. Die Datei konnte nicht geschrieben oder ihre Daten konnten nicht kodiert werden.</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="700"/>
        <source>Open Timelapse</source>
        <translation>Zeitraffer öffnen</translation>
    </message>
    <message>
        <source>Open failed</source>
        <translation type="vanished">Öffnen fehlgeschlagen</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="719"/>
        <source>This file could not be opened. It is missing, unreadable, or not a valid timelapse recording.</source>
        <translation>Diese Datei konnte nicht geöffnet werden. Sie fehlt, ist nicht lesbar oder keine gültige Zeitrafferaufnahme.</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="778"/>
        <source>There is nothing recorded to play yet.</source>
        <translation>Es wurde noch nichts zum Abspielen aufgenommen.</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="785"/>
        <source>This recording belongs to a different document. Switch to that document to play it.</source>
        <translation>Diese Aufnahme gehört zu einem anderen Dokument. Wechseln Sie zu diesem Dokument, um sie abzuspielen.</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="790"/>
        <source>Playback is not available yet.</source>
        <translation>Die Wiedergabe ist noch nicht verfügbar.</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="806"/>
        <source>This recording was saved in a form that cannot be replayed.</source>
        <translation>Diese Aufnahme wurde in einer Form gespeichert, die nicht abgespielt werden kann.</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="811"/>
        <source>This recording&apos;s saved data is incomplete and cannot be fully replayed.</source>
        <translation>Die gespeicherten Daten dieser Aufnahme sind unvollständig und können nicht vollständig abgespielt werden.</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="817"/>
        <source>Some recorded frames are no longer reachable in the current history and cannot be played.</source>
        <translation>Einige aufgenommene Frames sind im aktuellen Verlauf nicht mehr erreichbar und können nicht abgespielt werden.</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="822"/>
        <source>This recording&apos;s history no longer matches; it cannot be replayed from here.</source>
        <translation>Der Verlauf dieser Aufnahme stimmt nicht mehr überein; sie kann von hier aus nicht abgespielt werden.</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="836"/>
        <source>This recording was saved in an earlier form whose frames cannot be told apart reliably, so it will not be replayed.</source>
        <translation>Diese Aufnahme wurde in einer früheren Form gespeichert, deren Frames sich nicht zuverlässig unterscheiden lassen. Sie wird daher nicht abgespielt.</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="839"/>
        <source>This recording cannot be played.</source>
        <translation>Diese Aufnahme kann nicht abgespielt werden.</translation>
    </message>
    <message>
        <source>Cannot play</source>
        <translation type="vanished">Abspielen nicht möglich</translation>
    </message>
    <message>
        <source>Playback failed</source>
        <translation type="vanished">Wiedergabe fehlgeschlagen</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="493"/>
        <source>Recording Stopped</source>
        <translation>Aufnahme beendet</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="567"/>
        <source>Different Document</source>
        <translation>Anderes Dokument</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="597"/>
        <location filename="../ui/timelapse_controls.py" line="615"/>
        <location filename="../ui/timelapse_controls.py" line="632"/>
        <source>Save Failed</source>
        <translation>Speichern fehlgeschlagen</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="717"/>
        <source>Open Failed</source>
        <translation>Öffnen fehlgeschlagen</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="869"/>
        <source>Cannot Play</source>
        <translation>Abspielen nicht möglich</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="877"/>
        <source>Playback Failed</source>
        <translation>Wiedergabe fehlgeschlagen</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="878"/>
        <source>This recording could not be replayed.</source>
        <translation>Diese Aufnahme konnte nicht abgespielt werden.</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="965"/>
        <source>Frame {0} of {1}</source>
        <translation>Frame {0} von {1}</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="970"/>
        <source>Recorded frames: {0}</source>
        <translation>Aufgenommene Frames: {0}</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="1002"/>
        <source>Stop Recording</source>
        <translation>Aufnahme beenden</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="1002"/>
        <source>Record</source>
        <translation>Aufnehmen</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="1007"/>
        <source>Pause</source>
        <translation>Pause</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="1007"/>
        <source>Play</source>
        <translation>Abspielen</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="1011"/>
        <source>Timelapse</source>
        <translation>Zeitraffer</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="1012"/>
        <source>Timelapse controls</source>
        <translation>Zeitraffersteuerung</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="1013"/>
        <source>Save…</source>
        <translation>Speichern…</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="1014"/>
        <source>Open…</source>
        <translation>Öffnen…</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="1015"/>
        <source>Stop</source>
        <translation>Stopp</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="1016"/>
        <source>Timelapse position</source>
        <translation>Zeitrafferposition</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="1017"/>
        <source>Playback speed</source>
        <translation>Wiedergabegeschwindigkeit</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="1022"/>
        <source>Playback refusal reason</source>
        <translation>Grund für die abgelehnte Wiedergabe</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="1023"/>
        <source>Recorded frame count</source>
        <translation>Anzahl aufgenommener Frames</translation>
    </message>
</context>
<context>
    <name>Timelapse_Frame_View</name>
    <message>
        <location filename="../ui/timelapse_frame_view.py" line="52"/>
        <location filename="../ui/timelapse_frame_view.py" line="116"/>
        <source>Reopened recording — not the current document</source>
        <translation>Wieder geöffnete Aufnahme – nicht das aktuelle Dokument</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_frame_view.py" line="110"/>
        <source>Reopened Recording</source>
        <translation>Wieder geöffnete Aufnahme</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_frame_view.py" line="111"/>
        <source>Reopened timelapse recording</source>
        <translation>Wieder geöffnete Zeitrafferaufnahme</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_frame_view.py" line="113"/>
        <source>Reopened recording — this is not your current document</source>
        <translation>Wieder geöffnete Aufnahme – dies ist nicht Ihr aktuelles Dokument</translation>
    </message>
</context>
<context>
    <name>Timeline_Grid_View</name>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="555"/>
        <source>Toggle Cel Visibility</source>
        <extracomment>Emitted with the frame index a selection (of any kind) settled on (REQ-P5-UI-023). Pushes no command. Emitted with the ``layer_id`` a cell/row-header selection settled on (REQ-P5-UI-023). Pushes no command. Emitted with the frame index the cursor is scrubbing over during a body drag away from any occupied cell (REQ-P5-UI-025). Pushes no command. Emitted when a Ctrl+right-click removal was refused because the target document has only one frame left (D-22). ``Document._ensure_frame_removable`` is the single, unconditional owner of that invariant; this view asks the bound document itself (``len(document.frames)``) rather than keeping a second, independently-maintained notion of &quot;removable&quot; — so the two can never drift apart. Pushes no command; the gesture stays inert.</extracomment>
        <translation>Cel-Sichtbarkeit umschalten</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="591"/>
        <source>Create Cel Here</source>
        <translation>Cel hier erstellen</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="593"/>
        <source>Create a new drawing on this track in this frame</source>
        <translation>Eine neue Zeichnung auf dieser Spur in diesem Frame erstellen</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="611"/>
        <source>Create Cel</source>
        <translation>Cel erstellen</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="644"/>
        <source>Remove Frame</source>
        <translation>Frame entfernen</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="668"/>
        <source>Reorder Frame</source>
        <translation>Frame umordnen</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="831"/>
        <source>Copy Cel</source>
        <translation>Cel kopieren</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="831"/>
        <source>Move Cel</source>
        <translation>Cel verschieben</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="854"/>
        <source>Timeline grid</source>
        <translation>Zeitleistenraster</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="857"/>
        <source>Frames as columns, layer tracks as rows; drag a header to reorder, drag a drawing to move it (hold Ctrl to copy), or open the context menu on an empty cell to create a cel there</source>
        <translation>Frames als Spalten, Ebenenspuren als Zeilen; einen Spalten- oder Zeilenkopf zum Umordnen ziehen, eine Zeichnung zum Verschieben ziehen (zum Kopieren Ctrl gedrückt halten) oder auf einer leeren Zelle das Kontextmenü öffnen, um dort ein Cel zu erstellen</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="862"/>
        <source>Frame headers</source>
        <translation>Frame-Spaltenköpfe</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="863"/>
        <source>Layer track headers</source>
        <translation>Zeilenköpfe der Ebenenspuren</translation>
    </message>
</context>
<context>
    <name>Timeline_Panel</name>
    <message>
        <location filename="../ui/timeline_panel.py" line="274"/>
        <source>Frame %1</source>
        <extracomment>Index of the strip surface in the cell-surface QStackedWidget — the default (REQ-P5-UI-020: &quot;the strip is the default&quot;). Not a domain constant (Article II does not reach a fixed widget-stack index); grouped with the other presentation literals this module already carries. Longest edge (px) of a cached per-cell frame thumbnail. Presentation-only sizing (like ``_SWATCH_PX`` in ``main_window``); the resident buffer is never culled — only the small display thumbnail is downscaled (F7). Ceiling for the per-frame duration spin box (ms). A presentation-only cap on how high the editor spins (like ``_THUMBNAIL_EDGE``); it is NOT a domain tuning value — the authoritative bound is the logic ``make_set_frame_duration_command`` positive-int guard, which alone validates. Emitted with the frame index a click/keyboard selected (settled — onion on). Emitted with the frame index the cursor is dragging over (scrub — onion off). Emitted with a ``layer_id`` the grid cell surface&apos;s selection settled on (REQ-P5-UI-023, BF-G1); the strip has no layer axis and never emits this.</extracomment>
        <translation>Frame %1</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="282"/>
        <source>Frame %1 — %2 ms</source>
        <translation>Frame %1 – %2 ms</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="396"/>
        <location filename="../ui/timeline_panel.py" line="515"/>
        <source>Add Frame</source>
        <translation>Frame hinzufügen</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="408"/>
        <location filename="../ui/timeline_panel.py" line="517"/>
        <source>Remove Frame</source>
        <translation>Frame entfernen</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="419"/>
        <location filename="../ui/timeline_panel.py" line="519"/>
        <source>Duplicate Frame</source>
        <translation>Frame duplizieren</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="452"/>
        <source>Reorder Frame</source>
        <translation>Frame umordnen</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="468"/>
        <source>Set Frame Duration</source>
        <translation>Frame-Dauer festlegen</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="509"/>
        <source>Timeline panel</source>
        <translation>Zeitleistenbedienfeld</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="510"/>
        <source>Frame actions</source>
        <translation>Frame-Aktionen</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="511"/>
        <source>Frame strip</source>
        <translation>Frame-Leiste</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="513"/>
        <source>Frames left-to-right in playback order; drag to reorder</source>
        <translation>Frames von links nach rechts in Wiedergabereihenfolge; zum Umordnen ziehen</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="516"/>
        <source>Insert a new frame after the active one</source>
        <translation>Einen neuen Frame nach dem aktiven einfügen</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="518"/>
        <source>Delete the active frame</source>
        <translation>Den aktiven Frame löschen</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="521"/>
        <source>Insert a copy of the active frame after it</source>
        <translation>Eine Kopie des aktiven Frames danach einfügen</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="523"/>
        <source>Grid View</source>
        <translation>Rasteransicht</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="525"/>
        <source>Show frames and layer tracks as a grid instead of a strip</source>
        <translation>Frames und Ebenenspuren als Raster statt als Leiste anzeigen</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="527"/>
        <source>Timeline cell surface</source>
        <translation>Zellenfläche der Zeitleiste</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="528"/>
        <source>Duration</source>
        <translation>Dauer</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="530"/>
        <source> ms</source>
        <translation> ms</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="531"/>
        <source>Frame duration</source>
        <translation>Frame-Dauer</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="533"/>
        <source>Display time of the active frame, in milliseconds</source>
        <translation>Anzeigedauer des aktiven Frames in Millisekunden</translation>
    </message>
</context>
<context>
    <name>User_Guide_Dialog</name>
    <message>
        <location filename="../ui/user_guide.py" line="519"/>
        <source>Could not load this topic:

%1</source>
        <extracomment>Qt roles that would resolve an anchor to the network or the local filesystem; the viewer is fully offline (REQ-UG-UI-007), so a click on such a link is a no-op — it is never fetched. The UserRole slot carrying a topic id on a ToC / results item. The in-guide markdown image URL the mark resolves against. The guide pages reference the mark as ``![PixelArt Creator](pac-logo.png)`` under this EXACT string -- it is the contract between the content and this widget&apos;s document-resource registration; do not change it here. A reader callable: a bundle-relative content ref -&gt; the Markdown text. Defaults to the defensive ``data`` reader; injectable so headless tests can substitute a fixture reader without touching the real bundle. A locale provider: returns the active UI locale code (e.g. ``&quot;en&quot;``). Defaults to the guide&apos;s default locale; the main window passes the LanguageManager&apos;s ``current_language`` so content follows the UI language (REQ-UG-UI-011 / CL-3). Qt&apos;s scale for a char format&apos;s font-size adjustment (``+1`` is 1.2 times the base size, ``+2`` 1.5, ``+3`` 2.0); the markdown importer gives a heading the adjustment ``4 - level``. Used to find the size a heading would be drawn at, so it can be rounded to a whole multiple of the pixel font&apos;s em. Emitted when the hidden logo switch is toggled (the new on/off state), so the owner can remember it (``REQ-VI-UI-017``).</extracomment>
        <translation>Dieses Thema konnte nicht geladen werden:

%1</translation>
    </message>
    <message>
        <location filename="../ui/user_guide.py" line="578"/>
        <source>The User Guide content could not be loaded:

%1</source>
        <translation>Der Inhalt des Benutzerhandbuchs konnte nicht geladen werden:

%1</translation>
    </message>
    <message>
        <location filename="../ui/user_guide.py" line="581"/>
        <source>The User Guide content could not be loaded.</source>
        <translation>Der Inhalt des Benutzerhandbuchs konnte nicht geladen werden.</translation>
    </message>
    <message>
        <location filename="../ui/user_guide.py" line="721"/>
        <location filename="../ui/user_guide.py" line="722"/>
        <source>User Guide</source>
        <translation>Benutzerhandbuch</translation>
    </message>
    <message>
        <location filename="../ui/user_guide.py" line="723"/>
        <source>Search the guide…</source>
        <translation>Im Handbuch suchen…</translation>
    </message>
    <message>
        <location filename="../ui/user_guide.py" line="724"/>
        <source>Search the guide</source>
        <translation>Im Handbuch suchen</translation>
    </message>
    <message>
        <location filename="../ui/user_guide.py" line="725"/>
        <source>Guide contents</source>
        <translation>Inhaltsverzeichnis des Handbuchs</translation>
    </message>
    <message>
        <location filename="../ui/user_guide.py" line="726"/>
        <source>Search results</source>
        <translation>Suchergebnisse</translation>
    </message>
    <message>
        <location filename="../ui/user_guide.py" line="727"/>
        <source>Guide content</source>
        <translation>Inhalt des Handbuchs</translation>
    </message>
</context>
<context>
    <name>Vanishing_Point_Dialog</name>
    <message>
        <location filename="../ui/vanishing_point_dialog.py" line="156"/>
        <source>1-point</source>
        <translation>1-Punkt</translation>
    </message>
    <message>
        <location filename="../ui/vanishing_point_dialog.py" line="157"/>
        <source>2-point</source>
        <translation>2-Punkt</translation>
    </message>
    <message>
        <location filename="../ui/vanishing_point_dialog.py" line="158"/>
        <source>3-point</source>
        <translation>3-Punkt</translation>
    </message>
    <message>
        <location filename="../ui/vanishing_point_dialog.py" line="162"/>
        <source>Configure Perspective</source>
        <translation>Perspektive konfigurieren</translation>
    </message>
    <message>
        <location filename="../ui/vanishing_point_dialog.py" line="163"/>
        <source>Vanishing points</source>
        <translation>Fluchtpunkte</translation>
    </message>
    <message>
        <location filename="../ui/vanishing_point_dialog.py" line="164"/>
        <source>Horizon Y</source>
        <translation>Horizont Y</translation>
    </message>
    <message>
        <location filename="../ui/vanishing_point_dialog.py" line="165"/>
        <source>Vanishing-point mode</source>
        <translation>Fluchtpunktmodus</translation>
    </message>
    <message>
        <location filename="../ui/vanishing_point_dialog.py" line="166"/>
        <source>Horizon Y position</source>
        <translation>Y-Position des Horizonts</translation>
    </message>
    <message>
        <location filename="../ui/vanishing_point_dialog.py" line="170"/>
        <source>Vanishing point {n}</source>
        <translation>Fluchtpunkt {n}</translation>
    </message>
    <message>
        <location filename="../ui/vanishing_point_dialog.py" line="172"/>
        <source>X</source>
        <translation>X</translation>
    </message>
    <message>
        <location filename="../ui/vanishing_point_dialog.py" line="173"/>
        <source>Y</source>
        <translation>Y</translation>
    </message>
    <message>
        <location filename="../ui/vanishing_point_dialog.py" line="175"/>
        <source>Vanishing point {n} X</source>
        <translation>Fluchtpunkt {n} X</translation>
    </message>
    <message>
        <location filename="../ui/vanishing_point_dialog.py" line="178"/>
        <source>Vanishing point {n} Y</source>
        <translation>Fluchtpunkt {n} Y</translation>
    </message>
    <message>
        <location filename="../ui/vanishing_point_dialog.py" line="182"/>
        <source>OK</source>
        <translation>OK</translation>
    </message>
    <message>
        <location filename="../ui/vanishing_point_dialog.py" line="185"/>
        <source>Cancel</source>
        <translation>Abbrechen</translation>
    </message>
</context>
<context>
    <name>Version_History_Browser</name>
    <message>
        <location filename="../ui/version_history_browser.py" line="169"/>
        <source>Select a version to restore.</source>
        <extracomment>Column order of the version tree (presentation-only layout, not a domain value). QSS role-selector property (never a hard-coded colour): the status label carries the computed :class:`SyncState` as a dynamic property so BOTH themes can style it by role (``QLabel[syncState=&quot;diverged&quot;]`` etc.) — see D-13.</extracomment>
        <translation>Wählen Sie eine Version zum Wiederherstellen aus.</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/version_history_browser.py" line="174"/>
        <source>Version %1 — %n bytes (created marker %3).</source>
        <translation>
            <numerusform>Version %1 – %n Byte (Marker bei Erstellung: %3).</numerusform>
            <numerusform>Version %1 – %n Bytes (Marker bei Erstellung: %3).</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="185"/>
        <source>Up to date with the cloud.</source>
        <translation>Mit der Cloud auf dem neuesten Stand.</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="187"/>
        <source>Local changes have not been saved to the cloud yet.</source>
        <translation>Lokale Änderungen wurden noch nicht in der Cloud gespeichert.</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="189"/>
        <source>A newer version exists in the cloud.</source>
        <translation>In der Cloud gibt es eine neuere Version.</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="190"/>
        <source>Local and cloud history have diverged.</source>
        <translation>Lokaler und Cloud-Verlauf weichen voneinander ab.</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="195"/>
        <source>Cloud Version History</source>
        <translation>Cloud-Versionsverlauf</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="198"/>
        <source>Prior cloud saves, oldest first. Restoring opens the chosen version in a new tab — your current work is not overwritten.</source>
        <translation>Frühere Cloud-Speicherungen, älteste zuerst. Beim Wiederherstellen wird die gewählte Version in einem neuen Tab geöffnet – Ihre aktuelle Arbeit wird nicht überschrieben.</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="203"/>
        <source>Cloud sync status</source>
        <translation>Cloud-Synchronisierungsstatus</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="206"/>
        <source>Version</source>
        <translation>Version</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="207"/>
        <source>Marker</source>
        <translation>Marker</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="208"/>
        <source>Size (bytes)</source>
        <translation>Größe (Byte)</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="209"/>
        <source>Pinned</source>
        <translation>Angeheftet</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="210"/>
        <source>Parent</source>
        <translation>Vorgänger</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="213"/>
        <source>Yes</source>
        <translation>Ja</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="214"/>
        <source>No</source>
        <translation>Nein</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="222"/>
        <source>Restore</source>
        <translation>Wiederherstellen</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="223"/>
        <source>Cloud version list</source>
        <translation>Cloud-Versionsliste</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="224"/>
        <source>Restore selected version</source>
        <translation>Ausgewählte Version wiederherstellen</translation>
    </message>
</context>
<context>
    <name>_Node_Row</name>
    <message>
        <location filename="../ui/layer_panel.py" line="182"/>
        <source>Ref</source>
        <extracomment>A node address in the frame tree — the logic index path used by the document layer ops (top-level index, then indices descending through nested groups). A fully-shown mask (opaque alpha everywhere ⇒ no modulation, LOGIC-012).</extracomment>
        <translation>Ref</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="184"/>
        <source>Mask</source>
        <translation>Maske</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="186"/>
        <source>Smart</source>
        <translation>Smart</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="198"/>
        <source>Toggle Visibility</source>
        <translation>Sichtbarkeit umschalten</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="207"/>
        <source>Toggle Lock</source>
        <translation>Sperre umschalten</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="219"/>
        <source>Set Blend Mode</source>
        <translation>Mischmodus festlegen</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="253"/>
        <source>Set Opacity</source>
        <translation>Deckkraft festlegen</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="259"/>
        <source>V</source>
        <translation>Sb</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="260"/>
        <source>Toggle layer visibility</source>
        <translation>Ebenensichtbarkeit umschalten</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="261"/>
        <source>Visibility</source>
        <translation>Sichtbarkeit</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="262"/>
        <source>L</source>
        <translation>Sp</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="263"/>
        <source>Lock layer against painting</source>
        <translation>Ebene vor dem Bemalen sperren</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="264"/>
        <source>Lock</source>
        <translation>Sperre</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="265"/>
        <source>Layer name</source>
        <translation>Ebenenname</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="266"/>
        <source>Layer flags</source>
        <translation>Ebenenmarkierungen</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="267"/>
        <source>Layer opacity</source>
        <translation>Ebenendeckkraft</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="268"/>
        <source>Opacity</source>
        <translation>Deckkraft</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="269"/>
        <location filename="../ui/layer_panel.py" line="270"/>
        <source>Blend mode</source>
        <translation>Mischmodus</translation>
    </message>
</context>
<context>
    <name>_Project_Prefs_Menu</name>
    <message>
        <location filename="../ui/project_prefs_actions.py" line="72"/>
        <source>Ask me every time</source>
        <extracomment>A domain wider than this renders as a nested exclusive submenu rather than a single checkable action (plan §3.4) — a plain boolean-shaped preference (ask / suppressed) keeps the shipped single-checkbox rendering. Menu-rendering strings share one translation context with the class below so :func:`value_label_for` — a free function, exported for a future renderer (phase-6&apos;s settings dialog) — is caught by the same ``tr()`` extraction pass as the class&apos;s own strings.</extracomment>
        <translation>Jedes Mal nachfragen</translation>
    </message>
    <message>
        <location filename="../ui/project_prefs_actions.py" line="75"/>
        <source>Always pick up the library change</source>
        <translation>Änderung der Bibliothek immer übernehmen</translation>
    </message>
    <message>
        <location filename="../ui/project_prefs_actions.py" line="78"/>
        <source>Always keep the referenced version</source>
        <translation>Referenzierte Version immer beibehalten</translation>
    </message>
    <message>
        <location filename="../ui/project_prefs_actions.py" line="84"/>
        <source>Set to: %1</source>
        <translation>Festgelegt auf: %1</translation>
    </message>
    <message>
        <location filename="../ui/project_prefs_actions.py" line="219"/>
        <source>Confirm before overwriting a cel</source>
        <extracomment>The provider the caller supplies: returns the active document, or ``None`` when no document is open.</extracomment>
        <translation>Vor dem Überschreiben eines Cels bestätigen</translation>
    </message>
    <message>
        <location filename="../ui/project_prefs_actions.py" line="221"/>
        <source>When a referenced library asset changes</source>
        <translation>Wenn sich ein referenziertes Bibliotheks-Asset ändert</translation>
    </message>
    <message>
        <location filename="../ui/project_prefs_actions.py" line="227"/>
        <source>Confirm: %1</source>
        <translation>Bestätigen: %1</translation>
    </message>
    <message>
        <location filename="../ui/project_prefs_actions.py" line="230"/>
        <location filename="../ui/project_prefs_actions.py" line="231"/>
        <source>Project confirmations</source>
        <translation>Projektbestätigungen</translation>
    </message>
    <message>
        <location filename="../ui/project_prefs_actions.py" line="236"/>
        <source>Restore this confirmation so it asks again</source>
        <translation>Diese Bestätigung wiederherstellen, damit erneut nachgefragt wird</translation>
    </message>
</context>
<context>
    <name>_Tile_Pixel_Editor</name>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="113"/>
        <location filename="../ui/tileset_editor_panel.py" line="157"/>
        <source>Tile pixel editor</source>
        <extracomment>Thumbnail edge (px) for a tile swatch in the grid list (presentation-only, not a domain tuning value — cf. Palette_Panel&apos;s swatch size). On-screen pixel size of one tile pixel in the tile editor dialog.</extracomment>
        <translation>Tile-Pixel-Editor</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="115"/>
        <location filename="../ui/tileset_editor_panel.py" line="159"/>
        <source>Left-click to paint, right-click to erase</source>
        <translation>Linksklick zum Malen, Rechtsklick zum Radieren</translation>
    </message>
</context>
<context>
    <name>_Track_Table_Model</name>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="241"/>
        <source>Frame %1</source>
        <extracomment>Longest edge (px) of a cached per-cell thumbnail. Mirrors ``timeline_panel._THUMBNAIL_EDGE`` exactly (visual consistency between the two cell surfaces the toggle swaps between); a presentation-only sizing literal, not a domain tuning value (Article II does not reach it, like its strip twin). Custom data roles carried on every cell, alongside the standard Qt roles.</extracomment>
        <translation>Frame %1</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="258"/>
        <source>%1, %2</source>
        <translation>%1, %2</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="263"/>
        <source>%1, %2 — empty</source>
        <translation>%1, %2 – leer</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="270"/>
        <source>%1, track %2</source>
        <translation>%1, Spur %2</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="275"/>
        <source>%1, track %2, empty</source>
        <translation>%1, Spur %2, leer</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="280"/>
        <source>Occupied cell</source>
        <translation>Belegte Zelle</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="280"/>
        <source>Empty cell</source>
        <translation>Leere Zelle</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="328"/>
        <source>%1
%2 ms</source>
        <translation>%1
%2 ms</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/timeline_grid_view.py" line="333"/>
        <source>Frame %1, %n milliseconds</source>
        <translation>
            <numerusform>Frame %1, %n Millisekunde</numerusform>
            <numerusform>Frame %1, %n Millisekunden</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="343"/>
        <source>Track %1</source>
        <translation>Spur %1</translation>
    </message>
</context>
<context>
    <name>_WheelPad</name>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="309"/>
        <source>Colour wheel</source>
        <extracomment>Hue at the top of the circle, in degrees (achromatic fallback keeps this hue). Number of conical-gradient stops sweeping the hue circle (six primaries + wrap). Edge of a harmony/preview swatch button, px (presentation-only sizing). Minimum wheel diameter, px (presentation-only sizing). Marker radius drawn at the current hue/saturation, px. Keyboard nudge steps for the wheel (hue degrees / saturation fraction). Single left click — paint this swatch&apos;s colour, leave the wheel alone. Double left click / Space / Return — adopt this swatch&apos;s colour into the wheel, paint nothing. Emitted with ``(hue_degrees, saturation)`` when the user picks on the wheel.</extracomment>
        <translation>Farbrad</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="312"/>
        <source>Hue and saturation wheel; use the arrow keys or the numeric fields to pick a colour without a mouse</source>
        <translation>Farbton- und Sättigungsrad; Farbe ohne Maus mit den Pfeiltasten oder den Zahlenfeldern auswählen</translation>
    </message>
</context>
<context>
    <name>export</name>
    <message>
        <location filename="../ui/export_actions.py" line="98"/>
        <location filename="../ui/export_actions.py" line="109"/>
        <source>Export</source>
        <extracomment>The source document that was submitted for export (never the exported file&apos;s own bytes — REQ-P11-UI-014). The export settings as used for this run (JSON-scalar values only — bounded by ``logic.constants.MAX_METADATA_BYTES`` at ingress).</extracomment>
        <translation>Export</translation>
    </message>
    <message>
        <location filename="../ui/export_actions.py" line="99"/>
        <source>Open a document before exporting.</source>
        <translation>Öffnen Sie ein Dokument, bevor Sie exportieren.</translation>
    </message>
    <message>
        <location filename="../ui/export_actions.py" line="110"/>
        <source>Choose a destination path before exporting.</source>
        <translation>Wählen Sie einen Zielpfad, bevor Sie exportieren.</translation>
    </message>
</context>
<context>
    <name>theme</name>
    <message>
        <location filename="../ui/theme.py" line="161"/>
        <source>unknown style: %1</source>
        <extracomment>%1 is the internal style name that could not be found.</extracomment>
        <translation>Unbekannter Stil: %1</translation>
    </message>
    <message>
        <location filename="../ui/theme.py" line="166"/>
        <source>unknown theme: %1</source>
        <translation>Unbekanntes Design: %1</translation>
    </message>
</context>
<context>
    <name>tilemap_io</name>
    <message>
        <location filename="../ui/tilemap_io_actions.py" line="44"/>
        <source>Export Tiled Map</source>
        <extracomment>Tiled JSON file filter (format identifier, not a translated string).</extracomment>
        <translation>Tiled-Map exportieren</translation>
    </message>
    <message>
        <source>Export failed</source>
        <translation type="vanished">Export fehlgeschlagen</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_io_actions.py" line="55"/>
        <source>Export Failed</source>
        <translation>Export fehlgeschlagen</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_io_actions.py" line="57"/>
        <source>Could not export the map: %1</source>
        <translation>Die Map konnte nicht exportiert werden: %1</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_io_actions.py" line="80"/>
        <source>Import Tiled Map</source>
        <translation>Tiled-Map importieren</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_io_actions.py" line="96"/>
        <source>Import Failed</source>
        <translation>Import fehlgeschlagen</translation>
    </message>
    <message>
        <source>Import failed</source>
        <translation type="vanished">Import fehlgeschlagen</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_io_actions.py" line="98"/>
        <source>Could not import the map: %1</source>
        <translation>Die Map konnte nicht importiert werden: %1</translation>
    </message>
</context>
<context>
    <name>tool_icons</name>
    <message>
        <location filename="../ui/tool_icons.py" line="129"/>
        <source>unknown tool glyph id: %1</source>
        <extracomment>The importable package the glyph bundle is shipped inside (package data), matching ``data/guide_content.py``&apos;s ``BUNDLE_PACKAGE`` convention. Package-data subdirectory holding the eleven glyphs, relative to :data:`_ICON_PACKAGE` (``pixelart_creator/icons/tools/``). SVG file extension for a glyph resource. Square render size, in device-independent pixels, for the rasterised glyph and its tinted pixmap. One named constant, referenced everywhere a size is needed in this module (S12) — this module owns no other size. The theme role whose colour tints every glyph (`ui/theme.py`&apos;s role palette; `text` exists in both themes, QT-D1). The eleven shipped `tool_id`s, one per authored glyph stem (`pixelart_creator/icons/tools/&lt;id&gt;.svg`) — the exact `tool_id` class attributes carried by `ui/tools/*.py` (pencil, eraser, fill, line, picker, rectangle, ellipse, select_rect, select_lasso, select_wand, dither). Kept as a literal tuple here (not imported from each tool class) so this module has no dependency on the tool-strategy classes themselves — only on the glyph *ids* they happen to share.</extracomment>
        <translation>Unbekannte Werkzeugsymbol-ID: %1</translation>
    </message>
    <message>
        <location filename="../ui/tool_icons.py" line="136"/>
        <source>missing tool glyph asset for: %1</source>
        <translation>Fehlende Werkzeugsymboldatei für: %1</translation>
    </message>
    <message>
        <location filename="../ui/tool_icons.py" line="153"/>
        <source>unknown theme: %1</source>
        <translation>Unbekanntes Design: %1</translation>
    </message>
</context>
<context>
    <name>tools</name>
    <message>
        <location filename="../ui/tools/dither_tool.py" line="65"/>
        <source>Dither</source>
        <extracomment>The two dither modes accepted by ``logic.dither.make_dither_command``.</extracomment>
        <translation>Dithering</translation>
    </message>
    <message>
        <location filename="../ui/tools/ellipse_tool.py" line="29"/>
        <source>Ellipse</source>
        <translation>Ellipse</translation>
    </message>
    <message>
        <location filename="../ui/tools/eraser.py" line="25"/>
        <source>Eraser</source>
        <extracomment>Indexed buffers erase to palette index 0 (the buffer&apos;s own default value).</extracomment>
        <translation>Radiergummi</translation>
    </message>
    <message>
        <location filename="../ui/tools/fill.py" line="23"/>
        <source>Fill</source>
        <translation>Füllen</translation>
    </message>
    <message>
        <location filename="../ui/tools/lasso_tool.py" line="30"/>
        <source>Lasso Select</source>
        <translation>Lasso-Auswahl</translation>
    </message>
    <message>
        <location filename="../ui/tools/line.py" line="29"/>
        <source>Line</source>
        <translation>Linie</translation>
    </message>
    <message>
        <location filename="../ui/tools/magic_wand_tool.py" line="36"/>
        <source>Magic Wand</source>
        <extracomment>A wand click always (re)selects; it never starts a floating move. Colour tolerance; default exact match (CL-1). Set by the shell control.</extracomment>
        <translation>Zauberstab</translation>
    </message>
    <message>
        <location filename="../ui/tools/pencil.py" line="49"/>
        <source>Pencil</source>
        <translation>Stift</translation>
    </message>
    <message>
        <location filename="../ui/tools/rect_select_tool.py" line="23"/>
        <source>Rectangle Select</source>
        <translation>Rechteckauswahl</translation>
    </message>
    <message>
        <location filename="../ui/tools/rectangle_tool.py" line="29"/>
        <source>Rectangle</source>
        <translation>Rechteck</translation>
    </message>
</context>
<context>
    <name>widget</name>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="62"/>
        <source>Loop</source>
        <translation>Schleife</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="63"/>
        <source>Once</source>
        <translation>Einmal</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="64"/>
        <source>Ping-Pong</source>
        <translation>Ping-Pong</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="65"/>
        <source>Reverse</source>
        <translation>Rückwärts</translation>
    </message>
</context>
</TS>
