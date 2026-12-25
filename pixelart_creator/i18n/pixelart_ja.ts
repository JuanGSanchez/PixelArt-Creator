<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE TS>
<TS version="2.1" language="ja" sourcelanguage="en">
<context>
    <name>About_Dialog</name>
    <message>
        <location filename="../ui/about_dialog.py" line="280"/>
        <source>About PixelArt Creator</source>
        <extracomment>The dialog&apos;s fixed links, in the order shown (REQ-AV-UI-005).</extracomment>
        <translation>PixelArt Creator について</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="281"/>
        <source>About PixelArt Creator dialog</source>
        <translation>PixelArt Creator についてのダイアログ</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="283"/>
        <source>PixelArt Creator icon</source>
        <translation>PixelArt Creator のアイコン</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="284"/>
        <source>Application name</source>
        <translation>アプリケーション名</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="285"/>
        <source>Version:</source>
        <translation>バージョン:</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="286"/>
        <source>Application version</source>
        <translation>アプリケーションのバージョン</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="287"/>
        <source>Licence:</source>
        <translation>ライセンス:</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="288"/>
        <source>Licence name</source>
        <translation>ライセンス名</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="289"/>
        <source>Environment:</source>
        <translation>環境:</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="290"/>
        <source>Environment summary</source>
        <translation>環境の概要</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="294"/>
        <source>Repository</source>
        <translation>リポジトリ</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="295"/>
        <source>Documentation</source>
        <translation>ドキュメント</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="296"/>
        <source>Releases</source>
        <translation>リリース</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="307"/>
        <source>&amp;Copy</source>
        <translation>コピー</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="308"/>
        <source>Copy environment summary</source>
        <translation>環境の概要をコピー</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="309"/>
        <source>C&amp;lose</source>
        <translation>閉じる</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="310"/>
        <source>Close the About dialog</source>
        <translation>PixelArt Creator についてのダイアログを閉じる</translation>
    </message>
    <message>
        <location filename="../ui/about_dialog.py" line="314"/>
        <source>unknown</source>
        <translation>不明</translation>
    </message>
</context>
<context>
    <name>Asset_Library_Panel</name>
    <message>
        <location filename="../ui/asset_library_panel.py" line="162"/>
        <source>Broken reference</source>
        <extracomment>Emitted with the selected entry&apos;s ``asset_id`` (``&quot;&quot;`` when cleared). The active filter driven by the search panel (empty = full catalog).</extracomment>
        <translation>参照切れ</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_panel.py" line="186"/>
        <source>Sprite</source>
        <translation>スプライト</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_panel.py" line="187"/>
        <source>Animation</source>
        <translation>アニメーション</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_panel.py" line="188"/>
        <source>Tileset</source>
        <translation>タイルセット</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_panel.py" line="189"/>
        <source>Tilemap</source>
        <translation>タイルマップ</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_panel.py" line="190"/>
        <source>Palette</source>
        <translation>パレット</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_panel.py" line="195"/>
        <source>Asset library</source>
        <translation>アセットライブラリ</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_panel.py" line="197"/>
        <source>Name</source>
        <translation>名前</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_panel.py" line="197"/>
        <source>Kind</source>
        <translation>種類</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_panel.py" line="197"/>
        <source>Tags</source>
        <translation>タグ</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_panel.py" line="197"/>
        <source>Status</source>
        <translation>状態</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_panel.py" line="199"/>
        <source>Catalog assets</source>
        <translation>カタログのアセット</translation>
    </message>
</context>
<context>
    <name>Asset_Library_Session</name>
    <message>
        <location filename="../ui/asset_library_actions.py" line="507"/>
        <source>Import asset artifact</source>
        <extracomment>Emitted after any change to the catalog (add / remove / tag do-undo) so the bound panels re-read and repaint. No payload — panels pull the fresh catalog. Emitted after the dependency graph is replaced so the dependency-graph view and the passive break surface re-read and repaint. No payload. Emitted after a registration action commits — carries the :class:`RegistrationOutcome` (REQ-P11-UI-017). Emitted when a registration action cannot commit — carries a translatable message; the catalog, store and revision history are all left unchanged (REQ-P11-UI-017). Emitted when the user cancels the registration prompt — cancelling is not a failure (REQ-P11-UI-017; RP-4). Emitted after a successful registration&apos;s derived dependency edges are computed (ruling P11-R6, REQ-P11-LOGIC-010 / REQ-P11-UI-018) — carries the **accumulated** edge set (this session&apos;s current graph edges plus the newly derived ones), because the bound consumer (:meth:`~pixelart_creator.ui.dependency_graph_view.Dependency_Graph_View. show_edges`) *replaces* the graph it is handed rather than merging into it. This session never calls :meth:`set_graph` itself and never imports the view — ``show_edges`` alone decides whether the accumulated set is accepted (and, on a closed cycle, rejected passively, the prior graph kept) — see ``main_window.py``&apos;s connection of this signal. Emitted after a single library artifact (``.pixasset``) is imported and merged + committed into the already-open library (ruling P11-R5, REQ-P11-UI-015/-016) — carries the imported ``Tuple[AssetDescriptor, ...]``. Emitted when a library-artifact import cannot commit — a translatable message; the catalog and store are unchanged. Emitted when the user cancels the &quot;Import asset artifact&quot; file dialog. Emitted after a chosen catalog subset is written to a library artifact file (REQ-P11-UI-016) — carries the destination path as ``str``. Emitted when a library-subset export cannot complete — a translatable message; no file is written. Emitted when the user cancels the &quot;Export asset artifact&quot; file dialog. Emitted after a project + its whole reference set is written to a ``.pixbundle`` file (the shipped :func:`~pixelart_creator.data.asset_export.export_project_bundle`, unchanged) — carries the destination path as ``str``. Emitted when a project-bundle export cannot complete — a translatable message; no file is written. Emitted when the user cancels the &quot;Export project bundle&quot; file dialog. Emitted after a ``.pixbundle`` is reconstructed into a new project directory (the shipped :func:`~pixelart_creator.data.asset_export.import_project_bundle`, unchanged) — carries the ``(Document, AssetCatalog)`` tuple. This session&apos;s own catalog is untouched: the bundle reconstructs a **new** project, never merging into the open library (plan Section 3.7). Emitted when a project-bundle import cannot complete — a translatable message; ``target_dir`` is left exactly as it was (the shipped function&apos;s own atomic-move guarantee). Emitted when the user cancels the &quot;Import project bundle&quot; file dialog. The shared undo stack the tag commands push onto (REQ-P11-UI-002). The durable catalog root once bound (REQ-P11-DATA-008); ``None`` until :meth:`bind_root` is called, so an unbound session stays purely in-memory. The content-addressable store the registration actions write blobs through, once bound; ``None`` until :meth:`bind_content_store`. The revision store the registration actions record through, once bound; ``None`` until :meth:`bind_revision_store`.</extracomment>
        <translation>アセットファイルをインポート</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="508"/>
        <location filename="../ui/asset_library_actions.py" line="571"/>
        <source>Asset artifact (*%1)</source>
        <translation>アセットファイル (*%1)</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="519"/>
        <source>&quot;%1&quot; is a project bundle, not a single asset. Use &quot;Import project bundle…&quot; instead.</source>
        <translation>“%1” は単一のアセットではなく、プロジェクトバンドルです。代わりに [プロジェクトバンドルをインポート…] を使用してください。</translation>
    </message>
    <message>
        <source>Import asset</source>
        <translation type="vanished">アセットをインポート</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="524"/>
        <location filename="../ui/asset_library_actions.py" line="739"/>
        <source>Import Asset</source>
        <translation>アセットをインポート</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="570"/>
        <source>Export asset artifact</source>
        <translation>アセットファイルをエクスポート</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="625"/>
        <source>Export project bundle</source>
        <translation>プロジェクトバンドルをエクスポート</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="626"/>
        <location filename="../ui/asset_library_actions.py" line="683"/>
        <source>Project bundle (*%1)</source>
        <translation>プロジェクトバンドル (*%1)</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="682"/>
        <source>Import project bundle</source>
        <translation>プロジェクトバンドルをインポート</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="733"/>
        <source>Could not import the asset: %1</source>
        <translation>アセットをインポートできませんでした: %1</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="744"/>
        <source>Could not export the asset: %1</source>
        <translation>アセットをエクスポートできませんでした: %1</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="750"/>
        <source>Export Asset</source>
        <translation>アセットをエクスポート</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="1168"/>
        <source>Asset Registration</source>
        <translation>アセットの登録</translation>
    </message>
    <message>
        <source>Export asset</source>
        <translation type="vanished">アセットをエクスポート</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="757"/>
        <source>Could not export the project bundle: %1</source>
        <translation>プロジェクトバンドルをエクスポートできませんでした: %1</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="763"/>
        <source>Export Project Bundle</source>
        <translation>プロジェクトバンドルをエクスポート</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="770"/>
        <source>Could not import the project bundle: %1</source>
        <translation>プロジェクトバンドルをインポートできませんでした: %1</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="776"/>
        <source>Import Project Bundle</source>
        <translation>プロジェクトバンドルをインポート</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="841"/>
        <source>There is no active selection to register.</source>
        <translation>登録するアクティブな選択範囲がありません。</translation>
    </message>
    <message>
        <location filename="../ui/asset_library_actions.py" line="1162"/>
        <source>Could not register the asset: %1</source>
        <translation>アセットを登録できませんでした: %1</translation>
    </message>
    <message>
        <source>Asset registration</source>
        <translation type="vanished">アセットの登録</translation>
    </message>
</context>
<context>
    <name>Asset_Register_Dialog</name>
    <message numerus="yes">
        <location filename="../ui/asset_register_dialog.py" line="165"/>
        <source>Too many tags: %n given, %2 allowed.</source>
        <extracomment>Combo order = the five shipped kinds, in the vocabulary&apos;s own declaration order (``logic/asset_catalog.AssetKind`` — RP-1&apos;s &quot;five shipped kinds&quot;).</extracomment>
        <translation>
            <numerusform>タグが多すぎます: %n 個指定されていますが、許可されるのは %2 個です。</numerusform>
        </translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/asset_register_dialog.py" line="170"/>
        <source>Tag &quot;%1&quot; is too long (%n bytes allowed).</source>
        <translation>
            <numerusform>タグ “%1” が長すぎます (許可されるのは %n バイト)。</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="178"/>
        <source>Enter a name for this asset.</source>
        <translation>アセットの名前を入力してください。</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="190"/>
        <source>Register Asset</source>
        <translation>アセットを登録</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="191"/>
        <source>Asset registration prompt</source>
        <translation>アセット登録プロンプト</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="193"/>
        <source>Name</source>
        <translation>名前</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="194"/>
        <source>Asset display name</source>
        <translation>アセットの表示名</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="195"/>
        <source>Display name</source>
        <translation>表示名</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="197"/>
        <source>Kind</source>
        <translation>種類</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="198"/>
        <source>Asset kind</source>
        <translation>アセットの種類</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="199"/>
        <source>Sprite</source>
        <translation>スプライト</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="200"/>
        <source>Animation</source>
        <translation>アニメーション</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="201"/>
        <source>Tileset</source>
        <translation>タイルセット</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="202"/>
        <source>Tilemap</source>
        <translation>タイルマップ</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="203"/>
        <source>Palette</source>
        <translation>パレット</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="205"/>
        <source>Tags</source>
        <translation>タグ</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="206"/>
        <source>Asset tags, comma-separated</source>
        <translation>アセットのタグ (カンマ区切り)</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="207"/>
        <source>Optional tags, comma-separated</source>
        <translation>任意のタグ (カンマ区切り)</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="209"/>
        <source>Registration validation message</source>
        <translation>登録の検証メッセージ</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="213"/>
        <source>Register</source>
        <translation>登録</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="214"/>
        <source>Register asset</source>
        <translation>アセットを登録</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="217"/>
        <source>Cancel</source>
        <translation>キャンセル</translation>
    </message>
    <message>
        <location filename="../ui/asset_register_dialog.py" line="218"/>
        <source>Cancel registration</source>
        <translation>登録をキャンセル</translation>
    </message>
</context>
<context>
    <name>Asset_Reuse_Panel</name>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="254"/>
        <source>The selected asset is not available.</source>
        <extracomment>Columns of the in-project reference list (REQ-P11-UI-021 indicators). The selected asset row&apos;s ``asset_id`` is stashed on the name column (both trees). Column of the in-project reference list that shows the resolve state. Emitted with ``(asset_id, project)`` after a successful reference. Each open project&apos;s real, durable reference set (REQ-P11-UI-021), bound through :meth:`set_project_reference_set` or created empty by :meth:`add_project`. Never a predicate&apos;s own scratch state. In-project reference list — the resolve-state / shared-state indicators (REQ-P11-UI-021), over the *current* project&apos;s real reference set.</extracomment>
        <translation>選択したアセットは利用できません。</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="261"/>
        <source>Shared content for %1 is not available.</source>
        <translation>%1 の共有コンテンツは利用できません。</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="276"/>
        <source>%1 is already referenced in %2.</source>
        <translation>%1 は既に %2 で参照されています。</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="282"/>
        <source>Referenced %1 into %2.</source>
        <translation>%1 を %2 に参照として追加しました。</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="345"/>
        <location filename="../ui/asset_reuse_panel.py" line="408"/>
        <location filename="../ui/asset_reuse_panel.py" line="470"/>
        <location filename="../ui/asset_reuse_panel.py" line="484"/>
        <source>Shared</source>
        <translation>共有</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="357"/>
        <location filename="../ui/asset_reuse_panel.py" line="425"/>
        <source>Referenced by another open project</source>
        <translation>他の開いているプロジェクトから参照されています</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="404"/>
        <source>In library</source>
        <translation>ライブラリ内</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="406"/>
        <source>Not found in library</source>
        <translation>ライブラリに見つかりません</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="421"/>
        <source>This reference could not be found in the local library.</source>
        <translation>この参照はローカルライブラリに見つかりませんでした。</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/asset_reuse_panel.py" line="431"/>
        <source>%n unresolved reference(s) in this project.</source>
        <translation>
            <numerusform>このプロジェクトに未解決の参照が %n 件あります。</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="436"/>
        <source>All references resolve in the local library.</source>
        <translation>すべての参照がローカルライブラリで解決されます。</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="452"/>
        <source>Sprite</source>
        <translation>スプライト</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="453"/>
        <source>Animation</source>
        <translation>アニメーション</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="454"/>
        <source>Tileset</source>
        <translation>タイルセット</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="455"/>
        <source>Tilemap</source>
        <translation>タイルマップ</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="456"/>
        <source>Palette</source>
        <translation>パレット</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="462"/>
        <source>Cross-project reuse</source>
        <translation>プロジェクト間の再利用</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="463"/>
        <source>Project:</source>
        <translation>プロジェクト:</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="464"/>
        <source>Target project</source>
        <translation>対象プロジェクト</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="465"/>
        <location filename="../ui/asset_reuse_panel.py" line="466"/>
        <source>New project name</source>
        <translation>新しいプロジェクト名</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="467"/>
        <source>Add Project</source>
        <translation>プロジェクトを追加</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="468"/>
        <source>Add a project</source>
        <translation>プロジェクトを一覧に追加</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="470"/>
        <location filename="../ui/asset_reuse_panel.py" line="481"/>
        <source>Name</source>
        <translation>名前</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="470"/>
        <location filename="../ui/asset_reuse_panel.py" line="482"/>
        <source>Kind</source>
        <translation>種類</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="470"/>
        <source>Projects</source>
        <translation>プロジェクト</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="472"/>
        <source>Shared assets</source>
        <translation>共有アセット</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="473"/>
        <source>Reference into Project</source>
        <translation>プロジェクトに参照を追加</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="475"/>
        <source>Reference the selected asset into the project</source>
        <translation>選択したアセットをプロジェクトに参照として追加</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="477"/>
        <source>Reuse status</source>
        <translation>再利用の状態</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="478"/>
        <source>References in this project:</source>
        <translation>このプロジェクトの参照:</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="483"/>
        <source>Resolve state</source>
        <translation>解決状態</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="488"/>
        <source>References in the current project</source>
        <translation>現在のプロジェクトの参照</translation>
    </message>
    <message>
        <location filename="../ui/asset_reuse_panel.py" line="490"/>
        <source>Missing reference count</source>
        <translation>欠落している参照の数</translation>
    </message>
</context>
<context>
    <name>Asset_Search_Panel</name>
    <message>
        <location filename="../ui/asset_search_panel.py" line="133"/>
        <source>Sprite</source>
        <extracomment>The fixed display order of the kind combo (after the &quot;All kinds&quot; entry). Emitted with ``(name, tags, kind)`` whenever a control changes. ``name`` is a possibly-empty str, ``tags`` a list of str, ``kind`` an ``AssetKind`` or ``None``. The library panel consumes it via ``set_query``.</extracomment>
        <translation>スプライト</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="134"/>
        <source>Animation</source>
        <translation>アニメーション</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="135"/>
        <source>Tileset</source>
        <translation>タイルセット</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="136"/>
        <source>Tilemap</source>
        <translation>タイルマップ</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="137"/>
        <source>Palette</source>
        <translation>パレット</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="142"/>
        <source>Asset search and filter</source>
        <translation>アセットの検索とフィルター</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="143"/>
        <source>Name:</source>
        <translation>名前:</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="144"/>
        <location filename="../ui/asset_search_panel.py" line="145"/>
        <source>Search by name</source>
        <translation>名前で検索</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="146"/>
        <source>Tags:</source>
        <translation>タグ:</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="147"/>
        <source>Filter by tags (comma-separated)</source>
        <translation>タグで絞り込み (カンマ区切り)</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="148"/>
        <source>Filter by tags</source>
        <translation>タグで絞り込み</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="149"/>
        <source>Kind:</source>
        <translation>種類:</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="150"/>
        <source>Filter by kind</source>
        <translation>種類で絞り込み</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="151"/>
        <source>All kinds</source>
        <translation>すべての種類</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="154"/>
        <source>Clear</source>
        <translation>クリア</translation>
    </message>
    <message>
        <location filename="../ui/asset_search_panel.py" line="155"/>
        <source>Clear the search and filters</source>
        <translation>検索とフィルターをクリア</translation>
    </message>
</context>
<context>
    <name>Asset_Tagging_Panel</name>
    <message>
        <location filename="../ui/asset_tagging_panel.py" line="124"/>
        <location filename="../ui/asset_tagging_panel.py" line="154"/>
        <source>Tagging</source>
        <extracomment>The asset whose tags are being edited (``&quot;&quot;`` when none is selected).</extracomment>
        <translation>タグ付け</translation>
    </message>
    <message>
        <location filename="../ui/asset_tagging_panel.py" line="133"/>
        <source>Add tag &quot;%1&quot;</source>
        <translation>タグ “%1” を追加</translation>
    </message>
    <message>
        <location filename="../ui/asset_tagging_panel.py" line="163"/>
        <source>Remove tag &quot;%1&quot;</source>
        <translation>タグ “%1” を削除</translation>
    </message>
    <message>
        <location filename="../ui/asset_tagging_panel.py" line="198"/>
        <source>No asset selected</source>
        <translation>アセットが選択されていません</translation>
    </message>
    <message>
        <location filename="../ui/asset_tagging_panel.py" line="201"/>
        <source>Tags for: %1</source>
        <translation>タグの対象: %1</translation>
    </message>
    <message>
        <location filename="../ui/asset_tagging_panel.py" line="205"/>
        <source>Asset tagging</source>
        <translation>アセットのタグ付け</translation>
    </message>
    <message>
        <location filename="../ui/asset_tagging_panel.py" line="206"/>
        <source>Asset tags</source>
        <translation>アセットのタグ</translation>
    </message>
    <message>
        <location filename="../ui/asset_tagging_panel.py" line="207"/>
        <location filename="../ui/asset_tagging_panel.py" line="208"/>
        <source>New tag</source>
        <translation>新しいタグ</translation>
    </message>
    <message>
        <location filename="../ui/asset_tagging_panel.py" line="209"/>
        <source>Add Tag</source>
        <translation>タグを追加</translation>
    </message>
    <message>
        <location filename="../ui/asset_tagging_panel.py" line="210"/>
        <source>Add tag to asset</source>
        <translation>アセットにタグを追加</translation>
    </message>
    <message>
        <location filename="../ui/asset_tagging_panel.py" line="211"/>
        <source>Remove Tag</source>
        <translation>タグを削除</translation>
    </message>
    <message>
        <location filename="../ui/asset_tagging_panel.py" line="212"/>
        <source>Remove selected tag</source>
        <translation>選択したタグを削除</translation>
    </message>
</context>
<context>
    <name>Asset_Update_Prompt_Dialog</name>
    <message>
        <location filename="../ui/asset_update_prompt.py" line="491"/>
        <source>Library Asset Updated</source>
        <extracomment>This dialog&apos;s own outcome vocabulary — distinct from the *persisted* three-value preference domain (``&quot;ask&quot;`` / ``&quot;always_pick_up&quot;`` / ``&quot;always_keep_referenced&quot;``, declared in ``logic/asset_references.ASSET_LIBRARY_EDIT``): an outcome is what THIS prompt resolved to for ONE edit; the preference is what to do about FUTURE edits without asking. **Promoted aliases (ADR-0062, ruling P11-R13 — same &quot;one definition of a control, aliases kept so no call site moves&quot; move ruling P11-R11 made for ``data/asset_catalog_io.py``&apos;s ``_safe_asset_id`` / ``_resolve_within``, applied here in the other direction):** the canonical outcome domain now lives in the logic layer, :data:`~pixelart_creator.logic.asset_edit_decisions.DECISION_PICK_UP` / :data:`~pixelart_creator.logic.asset_edit_decisions.DECISION_KEEP`, at byte-identical values — these two names are retained, unchanged, as aliases so every existing reference in this module and its callers still resolves without moving. The two non-default members of ``ASSET_LIBRARY_EDIT.domain`` this prompt writes through :func:`~pixelart_creator.logic.project_prefs.with_value` (the registered seam validates membership; nothing here re-derives the domain). One session-memory entry key: ``(asset_id, edit_token)``. ``edit_token`` is ``None`` when the caller has no content-hash identity to hand yet (see :meth:`Asset_Update_Prompt_Dialog.decide`) — two ``None``-token calls with the same ``asset_id`` are therefore treated as the SAME edit, which is the exact, disclosed limit of this session memory absent a real per-edit identity (module docstring boundary note). Emitted once a button is clicked, before the dialog closes: ``(outcome, dont_ask_again)``. For a caller driving the dialog non-modally (``open()``); :meth:`decide` does not need it. **Per-edit session memory** (extended by plan §3.11 (2b)): &quot;the same edit does not ask again&quot; for :meth:`decide` (``REQ-P11-UI-022``&apos;s own acceptance clause), scoped to one project&apos;s session bucket so a different project (:data:`ProjectPrefs`, ``SC-P11-UI-023-3``) is never affected by another project&apos;s session memory. Keyed by ``id(prefs)`` -&gt; ``(prefs, {edit_key: outcome})`` when no ``project_key`` is supplied (today&apos;s byte-for-byte behaviour — the snapshot itself is held strongly alongside its id so a *live* entry&apos;s id can never be reused by an unrelated, later ``ProjectPrefs`` object, an ``is`` check on lookup is the defensive second line); keyed by the caller-supplied ``project_key`` (a ``str``) instead when one is given — the production route (``ui/main_window.py``, plan §3.11 (2b)), because ``document.prefs`` is *replaced* on any confirmation-preference toggle (``ui/project_prefs_actions.py:165/175``), which would silently orphan an ``id(prefs)``-keyed bucket. This dict itself is still in-memory, per-process runtime state — it is never itself written to disk, and it is never written through ``logic/project_prefs.py`` (that seam is reserved for the &quot;Don&apos;t ask again&quot; preference, ``REQ-P11-UI-023``, a materially different, explicit, durable choice). **Corrected (ADR-0062, ruling P11-R13):** this bucket is no longer the *only* record of an unticked decision — it can be **hydrated** at the start of a session from the durable, per-edit ledger (:class:`~pixelart_creator.logic.asset_edit_decisions.AssetEditDecisions`) via :meth:`prime_session`, and every fresh decision made through :meth:`decide` is handed to that method&apos;s optional ``on_decided`` callback so the caller can persist it (the write-ahead journal / the project-file save) — this module performs no I/O of its own; it only calls out. Disclosed cost, unchanged: a decided ``ProjectPrefs`` snapshot (or a live ``project_key`` bucket) is retained for the life of the process; call :meth:`forget_session` when a project closes to release it.</extracomment>
        <translation>ライブラリのアセットが更新されました</translation>
    </message>
    <message>
        <location filename="../ui/asset_update_prompt.py" line="492"/>
        <source>Library asset updated confirmation</source>
        <translation>ライブラリのアセット更新の確認</translation>
    </message>
    <message>
        <location filename="../ui/asset_update_prompt.py" line="493"/>
        <source>this asset</source>
        <translation>このアセット</translation>
    </message>
    <message>
        <location filename="../ui/asset_update_prompt.py" line="496"/>
        <source>The library asset &quot;%1&quot; has changed since your project last referenced it. Pick up the change, or keep the version your project already references?</source>
        <translation>ライブラリのアセット “%1” は、プロジェクトが最後に参照して以降に変更されています。変更を取り込みますか? それとも、プロジェクトが現在参照しているバージョンを維持しますか?</translation>
    </message>
    <message>
        <location filename="../ui/asset_update_prompt.py" line="501"/>
        <source>Library edit notice</source>
        <translation>ライブラリの編集通知</translation>
    </message>
    <message>
        <location filename="../ui/asset_update_prompt.py" line="502"/>
        <source>Don&apos;t ask again</source>
        <translation>今後は確認しない</translation>
    </message>
    <message>
        <location filename="../ui/asset_update_prompt.py" line="504"/>
        <source>Remember this choice for future edits of this asset</source>
        <translation>このアセットの今後の編集でもこの選択を使用する</translation>
    </message>
    <message>
        <location filename="../ui/asset_update_prompt.py" line="506"/>
        <source>Pick Up the Change</source>
        <translation>変更を取り込む</translation>
    </message>
    <message>
        <location filename="../ui/asset_update_prompt.py" line="508"/>
        <source>Pick up the library asset&apos;s change</source>
        <translation>ライブラリのアセットの変更を取り込む</translation>
    </message>
    <message>
        <location filename="../ui/asset_update_prompt.py" line="510"/>
        <source>Keep the Referenced Version</source>
        <translation>参照中のバージョンを維持</translation>
    </message>
    <message>
        <location filename="../ui/asset_update_prompt.py" line="512"/>
        <source>Keep the version this project already references</source>
        <translation>このプロジェクトが現在参照しているバージョンを維持</translation>
    </message>
</context>
<context>
    <name>Asset_Version_Browser</name>
    <message>
        <location filename="../ui/asset_version_browser.py" line="194"/>
        <source>%1 (current)</source>
        <extracomment>The selected row&apos;s revision ``content_hash`` is stashed on the order column. How many leading characters of a content hash the browser shows (the full hash is kept on the tooltip / item data — this is display abbreviation only, not identity). Emitted with the new head&apos;s ``content_hash`` after a successful restore (so a caller / test can react); no payload semantics beyond the reinstated head hash. The asset whose revisions are shown (``&quot;&quot;`` when none is selected).</extracomment>
        <translation>%1 (現在)</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="195"/>
        <location filename="../ui/asset_version_browser.py" line="240"/>
        <source>(unknown)</source>
        <translation>(不明)</translation>
    </message>
    <message>
        <source>Version history</source>
        <translation type="vanished">バージョン履歴</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="234"/>
        <location filename="../ui/asset_version_browser.py" line="260"/>
        <location filename="../ui/asset_version_browser.py" line="276"/>
        <source>Version History</source>
        <translation>バージョン履歴</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/asset_version_browser.py" line="242"/>
        <source>Revision %1 — %n bytes, marker %3, author %4</source>
        <translation>
            <numerusform>リビジョン %1 — %n バイト、マーカー %3、作成者 %4</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="332"/>
        <location filename="../ui/asset_version_browser.py" line="337"/>
        <source>Revisions of: %1</source>
        <translation>リビジョンの対象: %1</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="340"/>
        <source>No asset selected</source>
        <translation>アセットが選択されていません</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="344"/>
        <source>Asset version browser</source>
        <translation>アセットバージョンブラウザー</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="346"/>
        <source>#</source>
        <translation>#</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="346"/>
        <source>Created</source>
        <translation>作成日時</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="346"/>
        <source>Author</source>
        <translation>作成者</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="346"/>
        <source>Content</source>
        <translation>内容</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="348"/>
        <source>Asset revisions</source>
        <translation>アセットのリビジョン</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="349"/>
        <source>Revision details</source>
        <translation>リビジョンの詳細</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="350"/>
        <source>Inspect</source>
        <translation>詳細を表示</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="351"/>
        <source>Inspect selected revision</source>
        <translation>選択したリビジョンの詳細を表示</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="352"/>
        <source>Restore</source>
        <translation>復元</translation>
    </message>
    <message>
        <location filename="../ui/asset_version_browser.py" line="354"/>
        <source>Restore selected revision as a new head</source>
        <translation>選択したリビジョンを最新のリビジョンとして復元</translation>
    </message>
</context>
<context>
    <name>Assistant_Dock</name>
    <message>
        <location filename="../ui/assistant_dock.py" line="160"/>
        <source>No AI provider is configured. Use Configure… to set an endpoint and API key.</source>
        <extracomment>Provider of the active document (``None`` when no document tab is open). Provider of the current chat backend (a configured ``data/llm`` adapter, or ``None`` when the user has not configured a provider). Probed fresh on each send so a config change takes effect immediately; ``ui/`` never sees a provider/HTTP type. ``(commands, label)`` — the turn&apos;s ordered, unapplied reversible commands and a translatable undo label; the host wraps them in one ``AssistantCommand``. How many transcript messages have already been rendered (render the tail).</extracomment>
        <translation>AI プロバイダーが設定されていません。[設定…] でエンドポイントと API キーを設定してください。</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="168"/>
        <source>Open a document before chatting with the assistant.</source>
        <translation>アシスタントとチャットする前にドキュメントを開いてください。</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="185"/>
        <source>Assistant edit</source>
        <translation>アシスタントによる編集</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="191"/>
        <source>Assistant error: {0}</source>
        <translation>アシスタントエラー: {0}</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="211"/>
        <source>Confirm assistant action</source>
        <translation>アシスタントの操作の確認</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="214"/>
        <source>The assistant wants to run &quot;{0}&quot;, which cannot be reliably undone. Allow it?</source>
        <translation>アシスタントが “{0}” を実行しようとしています。この操作は確実には元に戻せません。許可しますか?</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="231"/>
        <source>Provider configuration saved.</source>
        <translation>プロバイダーの設定を保存しました。</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="240"/>
        <source>Working…</source>
        <translation>処理中…</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="253"/>
        <source>You</source>
        <translation>あなた</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="256"/>
        <source>Assistant</source>
        <translation>アシスタント</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="257"/>
        <source>(taking an action…)</source>
        <translation>(操作を実行中…)</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="259"/>
        <source>Action</source>
        <translation>操作</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="289"/>
        <source>AI Assistant</source>
        <translation>AI アシスタント</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="290"/>
        <source>AI assistant chat</source>
        <translation>AI アシスタントのチャット</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="291"/>
        <source>Assistant conversation</source>
        <translation>アシスタントとの会話</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="292"/>
        <source>Message to the assistant</source>
        <translation>アシスタントへのメッセージ</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="293"/>
        <source>Ask the assistant to edit…</source>
        <translation>アシスタントに編集を依頼…</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="294"/>
        <source>Send</source>
        <translation>送信</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="295"/>
        <source>Send message</source>
        <translation>メッセージを送信</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="296"/>
        <source>Configure…</source>
        <translation>設定…</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="297"/>
        <source>Configure AI provider</source>
        <translation>AI プロバイダーを設定</translation>
    </message>
    <message>
        <location filename="../ui/assistant_dock.py" line="298"/>
        <source>Assistant working indicator</source>
        <translation>アシスタントの処理中インジケーター</translation>
    </message>
</context>
<context>
    <name>Batch_Export_Panel</name>
    <message>
        <location filename="../ui/batch_export_panel.py" line="160"/>
        <source>%1 — done</source>
        <extracomment>Optional provider returning the document to export against (the active tab).</extracomment>
        <translation>%1 — 完了</translation>
    </message>
    <message>
        <location filename="../ui/batch_export_panel.py" line="167"/>
        <source>%1 — failed: %2</source>
        <translation>%1 — 失敗: %2</translation>
    </message>
    <message>
        <location filename="../ui/batch_export_panel.py" line="190"/>
        <source>Add Target…</source>
        <translation>エクスポート先を追加…</translation>
    </message>
    <message>
        <location filename="../ui/batch_export_panel.py" line="191"/>
        <source>Remove</source>
        <translation>削除</translation>
    </message>
    <message>
        <location filename="../ui/batch_export_panel.py" line="192"/>
        <source>Export All</source>
        <translation>すべてエクスポート</translation>
    </message>
    <message>
        <location filename="../ui/batch_export_panel.py" line="193"/>
        <source>Cancel</source>
        <translation>キャンセル</translation>
    </message>
    <message>
        <location filename="../ui/batch_export_panel.py" line="194"/>
        <source>Batch export</source>
        <translation>一括エクスポート</translation>
    </message>
    <message>
        <location filename="../ui/batch_export_panel.py" line="195"/>
        <source>Batch export targets</source>
        <translation>一括エクスポート先</translation>
    </message>
    <message>
        <location filename="../ui/batch_export_panel.py" line="196"/>
        <source>Batch export progress</source>
        <translation>一括エクスポートの進行状況</translation>
    </message>
    <message>
        <location filename="../ui/batch_export_panel.py" line="197"/>
        <source>Add export target</source>
        <translation>エクスポート先を追加</translation>
    </message>
    <message>
        <location filename="../ui/batch_export_panel.py" line="198"/>
        <source>Remove export target</source>
        <translation>エクスポート先を削除</translation>
    </message>
    <message>
        <location filename="../ui/batch_export_panel.py" line="199"/>
        <source>Export all targets</source>
        <translation>すべてのエクスポート先をエクスポート</translation>
    </message>
    <message>
        <location filename="../ui/batch_export_panel.py" line="200"/>
        <source>Cancel batch export</source>
        <translation>一括エクスポートをキャンセル</translation>
    </message>
</context>
<context>
    <name>Batch_Recolour_Panel</name>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="172"/>
        <source>Running…</source>
        <extracomment>Combo indices for the mapping mode (module-local UI enumeration). Upper bound for the index spin boxes — the widest palette a buffer can address (a display range for the spin control, not a domain tuning value). ``(ops, label)`` — the host should dispatch the ``batch_recolour`` op on the worker as one undoable grouped command (REQ-P8-UI-006/-009). Each pair is ``(src, dst)`` — ints for index mode, RGBA tuples for colour mode. Kept parallel to the visible list.</extracomment>
        <translation>実行中…</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="174"/>
        <source>Done</source>
        <translation>完了</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="175"/>
        <source>Idle</source>
        <translation>待機中</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="213"/>
        <source>Pick a colour</source>
        <translation>色を選択</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="222"/>
        <source>From: %1</source>
        <translation>変換元: %1</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="225"/>
        <source>To: %1</source>
        <translation>変換先: %1</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="238"/>
        <source>%1 → %2</source>
        <translation>%1 → %2</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="268"/>
        <source>Batch Recolour</source>
        <translation>一括色替え</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="289"/>
        <source>Mapping:</source>
        <translation>マッピング:</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="290"/>
        <source>Index remap</source>
        <translation>インデックスの置き換え</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="291"/>
        <source>Colour remap</source>
        <translation>色の置き換え</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="292"/>
        <source>Frame:</source>
        <translation>フレーム:</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="293"/>
        <source>Add Pair</source>
        <translation>ペアを追加</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="294"/>
        <source>Remove</source>
        <translation>削除</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="295"/>
        <source>Apply Batch Recolour</source>
        <translation>一括色替えを適用</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="297"/>
        <source>Batch recolour</source>
        <translation>一括色替え</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="298"/>
        <source>Recolour mapping mode</source>
        <translation>色替えマッピングのモード</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="299"/>
        <source>Target frame index</source>
        <translation>対象フレームの番号</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="300"/>
        <source>Source palette index</source>
        <translation>変換元パレットのインデックス</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="301"/>
        <source>Destination palette index</source>
        <translation>変換先パレットのインデックス</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="302"/>
        <source>Pick source colour</source>
        <translation>変換元の色を選択</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="303"/>
        <source>Pick destination colour</source>
        <translation>変換先の色を選択</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="304"/>
        <source>Recolour mapping pairs</source>
        <translation>色替えマッピングのペア</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="305"/>
        <source>Add a recolour pair</source>
        <translation>色替えペアを追加</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="306"/>
        <source>Remove the selected pair</source>
        <translation>選択したペアを削除</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="307"/>
        <source>Apply the batch recolour</source>
        <translation>一括色替えを適用</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="308"/>
        <source>Progress</source>
        <translation>進行状況</translation>
    </message>
    <message>
        <location filename="../ui/batch_recolour_panel.py" line="309"/>
        <source>Batch recolour progress</source>
        <translation>一括色替えの進行状況</translation>
    </message>
</context>
<context>
    <name>Branch_Diff_Dialog</name>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="214"/>
        <source>Metadata changes</source>
        <extracomment>The four op-tier groups, fixed display order (``REQ-P10-UI-016``) — matches ``branch_diff._CLASS_RANK``&apos;s declaration order (metadata, layer_attr, layer_order, raster; ``convergence.py:228``). Emitted with ``source_name`` when the user activates *Continue to merge*. This view performs **no** merge itself (``REQ-P10-UI-018``) — the caller runs the unchanged ``Branching_Session.merge_to_mainline`` (the same shipped path the panel&apos;s own Merge button uses, ``REQ-P10-UI-019``).</extracomment>
        <translation>メタデータの変更</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="215"/>
        <source>Layer attribute changes</source>
        <translation>レイヤー属性の変更</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="216"/>
        <source>Layer order changes</source>
        <translation>レイヤー順序の変更</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="217"/>
        <source>Raster (pixel) changes</source>
        <translation>ラスター (ピクセル) の変更</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="229"/>
        <source>Metadata &apos;{key}&apos; set to &apos;{value}&apos;</source>
        <translation>メタデータ “{key}” を “{value}” に設定</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="233"/>
        <source>Frame {frame}, layer {layer}: {attr} = {value}</source>
        <translation>フレーム {frame}、レイヤー {layer}: {attr} = {value}</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="237"/>
        <source>Frame {frame}: layer order changed</source>
        <translation>フレーム {frame}: レイヤー順序が変更されました</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="242"/>
        <source>Frame {frame}, layer {layer}: tile ({tile_x}, {tile_y})</source>
        <translation>フレーム {frame}、レイヤー {layer}: タイル ({tile_x}, {tile_y})</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="277"/>
        <source>Frame {frame}, layer {layer}: ({x}, {y}) {width}×{height}</source>
        <translation>フレーム {frame}、レイヤー {layer}: ({x}, {y}) {width}×{height}</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="304"/>
        <source>Diff: &apos;{source}&apos; vs &apos;{target}&apos;</source>
        <translation>差分: “{source}” と “{target}”</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="308"/>
        <location filename="../ui/branch_diff_dialog.py" line="309"/>
        <source>Branch diff</source>
        <translation>ブランチの差分</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="312"/>
        <source>Comparing branch &apos;{source}&apos; (source) against &apos;{target}&apos; (target). This is a snapshot taken now — the merge has not happened yet.</source>
        <translation>ブランチ “{source}” (ソース) を “{target}” (ターゲット) と比較しています。これは現時点のスナップショットで、マージはまだ実行されていません。</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="317"/>
        <source>Diff basis</source>
        <translation>差分の基準</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="322"/>
        <source>Checked: the recorded changes account for everything on this branch.</source>
        <translation>確認済み: このブランチのすべての変更が、記録された変更に含まれています。</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="329"/>
        <source>Warning: some changes on this branch are not recorded and will not be merged. {detail}</source>
        <translation>警告: このブランチの一部の変更は記録されておらず、マージされません。{detail}</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="333"/>
        <source>Supervision result</source>
        <translation>検証結果</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="336"/>
        <source>States whether the recorded operation log explains every change on this branch&apos;s live document.</source>
        <translation>記録された操作ログが、このブランチの現在のドキュメントのすべての変更を説明できているかどうかを示します。</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="343"/>
        <source>This branch has no changes to merge.</source>
        <translation>このブランチにはマージする変更がありません。</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="355"/>
        <source>No changes.</source>
        <translation>変更はありません。</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/branch_diff_dialog.py" line="357"/>
        <source>%n change(s).</source>
        <translation>
            <numerusform>%n 件の変更。</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="359"/>
        <source>{title} list</source>
        <translation>{title} の一覧</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/branch_diff_dialog.py" line="361"/>
        <source>%n entries.</source>
        <translation>
            <numerusform>%n 件のエントリ。</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="363"/>
        <source>Affected regions</source>
        <translation>影響を受ける領域</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="366"/>
        <source>Each region is reported at the whole {tile}×{tile} pixel tile granularity — a one-pixel change still covers a full tile here.</source>
        <translation>各領域は {tile}×{tile} ピクセルのタイル単位で報告されます。1 ピクセルの変更でも、ここではタイル全体が対象になります。</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="371"/>
        <source>Affected regions list</source>
        <translation>影響を受ける領域の一覧</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/branch_diff_dialog.py" line="373"/>
        <source>%n regions.</source>
        <translation>
            <numerusform>%n 個の領域。</numerusform>
        </translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/branch_diff_dialog.py" line="378"/>
        <source>%n operation(s) total, across %2 distinct target(s).</source>
        <translation>
            <numerusform>操作は合計 %n 件、異なる対象は %2 個です。</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="383"/>
        <source>Divergence total</source>
        <translation>差異の合計</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="385"/>
        <source>Continue to Merge</source>
        <translation>マージに進む</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="386"/>
        <source>Continue to merge</source>
        <translation>マージに進む</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="389"/>
        <source>Performs the same conflict-free merge as the branching panel&apos;s Merge control.</source>
        <translation>ブランチパネルの [マージ] と同じ、競合のないマージを実行します。</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="393"/>
        <location filename="../ui/branch_diff_dialog.py" line="394"/>
        <source>Close</source>
        <translation>閉じる</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="396"/>
        <source>Closes this view without merging or changing anything.</source>
        <translation>マージや変更を行わずに、このビューを閉じます。</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="408"/>
        <source>frames {frames}</source>
        <translation>フレーム {frames}</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="414"/>
        <source>layers {layers}</source>
        <translation>レイヤー {layers}</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="422"/>
        <source>attributes {attrs}</source>
        <translation>属性 {attrs}</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="431"/>
        <source>metadata keys {keys}</source>
        <translation>メタデータキー {keys}</translation>
    </message>
    <message>
        <location filename="../ui/branch_diff_dialog.py" line="437"/>
        <source>tiles {tiles}</source>
        <translation>タイル {tiles}</translation>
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
        <translation>ブランチ</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="365"/>
        <source>Open a project first.</source>
        <translation>先にプロジェクトを開いてください。</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="369"/>
        <location filename="../ui/branching_panel.py" line="499"/>
        <source>New Branch</source>
        <translation>新しいブランチ</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="369"/>
        <source>Branch name:</source>
        <translation>ブランチ名:</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="412"/>
        <location filename="../ui/branching_panel.py" line="503"/>
        <source>Merge</source>
        <translation>マージ</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/branching_panel.py" line="442"/>
        <source>Merged branch &apos;{name}&apos; (%n edits) into mainline — conflict-free.</source>
        <translation>
            <numerusform>ブランチ “{name}” (%n 件の編集) をメインラインにマージしました。競合はありません。</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="456"/>
        <source>{name} (active)</source>
        <translation>{name} (アクティブ)</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="475"/>
        <source>Open the pre-merge diff for the selected branch.</source>
        <translation>選択したブランチのマージ前の差分を開きます。</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="479"/>
        <source>Disabled: open a project first.</source>
        <translation>無効: 先にプロジェクトを開いてください。</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="484"/>
        <source>Disabled: select a feature branch, not mainline, to view its diff.</source>
        <translation>無効: 差分を表示するには、メインラインではなくフィーチャーブランチを選択してください。</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="491"/>
        <source>Branching</source>
        <translation>ブランチ</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="494"/>
        <source>Branch the project to edit a variation independently, then merge it back. Merges are conflict-free.</source>
        <translation>プロジェクトをブランチに分けてバリエーションを個別に編集し、後でマージして戻します。マージで競合は発生しません。</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="498"/>
        <source>Branches</source>
        <translation>ブランチ一覧</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="500"/>
        <source>Create a new branch</source>
        <translation>新しいブランチを作成</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="501"/>
        <source>Switch</source>
        <translation>切り替え</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="502"/>
        <source>Switch to the selected branch</source>
        <translation>選択したブランチに切り替え</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="505"/>
        <source>Merge the selected branch into mainline</source>
        <translation>選択したブランチをメインラインにマージ</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="507"/>
        <source>Open Diff</source>
        <translation>差分を開く</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="509"/>
        <source>Open the pre-merge diff for the selected branch</source>
        <translation>選択したブランチのマージ前の差分を開く</translation>
    </message>
    <message>
        <location filename="../ui/branching_panel.py" line="511"/>
        <source>Merge outcome</source>
        <translation>マージ結果</translation>
    </message>
</context>
<context>
    <name>Canvas_Size_Dialog</name>
    <message>
        <location filename="../ui/canvas_size_dialog.py" line="79"/>
        <source>Canvas Size</source>
        <translation>キャンバスサイズ</translation>
    </message>
    <message>
        <location filename="../ui/canvas_size_dialog.py" line="80"/>
        <source>Canvas size dialog</source>
        <translation>キャンバスサイズのダイアログ</translation>
    </message>
    <message>
        <location filename="../ui/canvas_size_dialog.py" line="81"/>
        <source>Target canvas width in pixels</source>
        <translation>変更後のキャンバスの幅 (ピクセル)</translation>
    </message>
    <message>
        <location filename="../ui/canvas_size_dialog.py" line="82"/>
        <source>Target canvas height in pixels</source>
        <translation>変更後のキャンバスの高さ (ピクセル)</translation>
    </message>
    <message>
        <location filename="../ui/canvas_size_dialog.py" line="83"/>
        <source>Width (px)</source>
        <translation>幅 (px)</translation>
    </message>
    <message>
        <location filename="../ui/canvas_size_dialog.py" line="84"/>
        <source>Height (px)</source>
        <translation>高さ (px)</translation>
    </message>
</context>
<context>
    <name>Canvas_View</name>
    <message>
        <location filename="../ui/canvas_view.py" line="319"/>
        <location filename="../ui/canvas_view.py" line="1451"/>
        <source>Canvas</source>
        <extracomment>Platform name reported by Qt when running without a windowing system. Emitted with the current zoom scale after any zoom change. Emitted with the buffer ``(x, y)`` when the canvas is right-clicked (seam). Emitted with the picked RGBA tuple when the colour-picker sets a colour. Emitted ``(is_active, is_copy)`` when a floating move/copy state changes (drives the shell&apos;s copy-mode status hint, REQ-P2-UI-032/-036). Emitted when a paint/mask-edit stroke is refused because the node it would change (active layer, or the layer or group whose mask is edited) is locked (D-05); the shell surfaces a &quot;layer is locked&quot; notice. Emitted when a left-click lands outside the active document&apos;s bounds (FIX 5, 2026-08-24 field defect): a click there must not arm a stroke, and must not fail silently — the shell surfaces a notice, following the ``lockedLayerEditRejected`` precedent exactly. Emitted when a paint/mask-edit is refused because the active layer is a REFERENCE or SMART layer (REQ-P3-UI-006 clause 5: non-editable targets are three classes, not two — locked, reference, and smart — and every one of them must be surfaced, never silently swallowed). Distinct from ``lockedLayerEditRejected`` so the shell can show the right notice; ``is_active_editable()`` returns ``False`` for all three classes, and this signal covers the two this view previously dropped on the floor. Emitted when a tool ran (the guards passed) but produced no pixel change — e.g. a flood fill on a region that already holds the picked colour (REQ-P1-UI-014), or a pencil placed on a pixel that already holds it — so no undo entry was pushed. An explicit, deliberate gesture (a completed colour-hub pick, REQ-P3-UI-006 clause 6) must never answer with silence even when it changed nothing. Emitted with the target frame index a ``Ctrl``+wheel / ``Ctrl``+middle- click frame gesture resolved to (REQ-IS-UI-010/-014); the shell routes it through the shipped frame-selection path. Pushes no command — frame navigation is view state (CL-13). Emitted when a confirmed ``Ctrl``+left-click (no floating move live) should add a frame after the active one (REQ-IS-UI-016); the shell builds and pushes the shipped undoable ``make_add_frame_command``. The three selection tools whose Shift/Alt modifiers stay the shipped add/subtract combine gesture (REQ-IS-UI-015) — Shift+drag pans for every other tool. Mirrors ``Main_Window._SELECTION_ENTRY_TOOL_IDS``. The wrapper every :class:`~pixelart_creator.ui.tools.base.ToolContext` is actually built with (see :class:`_RecordingUndoStack`); reads ``self._undo_stack``/``self._record_trace``/``self._recording_document`` live at each push, so `set_undo_stack`/`set_recording` need not rebuild it. A middle press awaiting the click/drag verdict (REQ-IS-UI-011): ``True`` between a middle press and either its release under ``CLICK_DRAG_THRESHOLD_PX`` (a click) or its promotion to ``_panning`` once the cursor travels past the threshold (a drag). A ``Ctrl``+left press awaiting the click/drag verdict (REQ-IS-UI-016, mirrors ``_middle_pending``): ``True`` between the press and either its release under ``CLICK_DRAG_THRESHOLD_PX`` (adds a frame) or its promotion to an ordinary paint/floating-move drag once the cursor travels past the threshold. The persisted Favourites model a plain wheel notch / unmodified middle click travel (REQ-IS-UI-008/-012); ``None`` until the shell binds one via :meth:`set_favourites_model`. The ``timestamp()`` of the RightButton press currently being dispatched through ``_menu_hook``, ``None`` for the keyboard (Menu key / Shift+F10) trigger. Consumed once via :meth:`pop_pending_right_press_timestamp` — deliberately NOT threaded as a third positional argument to ``_menu_hook`` itself, so the hook&apos;s signature (``Callable[[int, int], None]``) and every existing 2-argument hook (tests included) stay unchanged. Live mirror-centre override fed to ``logic.symmetry.mirror`` via each stroke&apos;s :class:`ToolContext` (D-28/CF-93); ``None`` keeps the shipped canvas-centre default. Fed by the shell&apos;s Symmetry_Panel. The guide currently being dragged (D-11), or ``None``. Raw (pre-snap) scene point at the start of the current stroke — the perspective direction-lock anchor (``logic.grids.perspective_snap``).</extracomment>
        <translation>キャンバス</translation>
    </message>
    <message>
        <location filename="../ui/canvas_view.py" line="321"/>
        <location filename="../ui/canvas_view.py" line="1453"/>
        <source>Pixel canvas: left-click to paint, middle-drag to pan</source>
        <translation>ピクセルキャンバス: 左クリックで描画、中ボタンのドラッグでパン</translation>
    </message>
    <message>
        <location filename="../ui/canvas_view.py" line="1343"/>
        <source>Remove guide</source>
        <translation>ガイドを削除</translation>
    </message>
    <message>
        <location filename="../ui/canvas_view.py" line="1354"/>
        <source>No canvas actions yet</source>
        <translation>キャンバス操作はまだありません</translation>
    </message>
</context>
<context>
    <name>Cel_Overwrite_Dialog</name>
    <message>
        <location filename="../ui/cel_overwrite_dialog.py" line="69"/>
        <source>Overwrite Existing Cel?</source>
        <translation>既存のセルを上書きしますか?</translation>
    </message>
    <message>
        <location filename="../ui/cel_overwrite_dialog.py" line="70"/>
        <source>Overwrite existing cel confirmation</source>
        <translation>既存セルの上書き確認</translation>
    </message>
    <message>
        <location filename="../ui/cel_overwrite_dialog.py" line="73"/>
        <source>The destination cell already has a drawing on it. Proceeding replaces that drawing. This can be undone.</source>
        <translation>対象のセルにはすでに描画があります。続行すると、その描画が置き換えられます。この操作は元に戻せます。</translation>
    </message>
    <message>
        <location filename="../ui/cel_overwrite_dialog.py" line="77"/>
        <source>Overwrite warning</source>
        <translation>上書きの警告</translation>
    </message>
    <message>
        <location filename="../ui/cel_overwrite_dialog.py" line="78"/>
        <source>Don&apos;t ask again for this project</source>
        <translation>このプロジェクトでは今後確認しない</translation>
    </message>
    <message>
        <location filename="../ui/cel_overwrite_dialog.py" line="80"/>
        <source>Suppress this confirmation for the current project</source>
        <translation>現在のプロジェクトでこの確認を表示しない</translation>
    </message>
    <message>
        <location filename="../ui/cel_overwrite_dialog.py" line="84"/>
        <location filename="../ui/cel_overwrite_dialog.py" line="85"/>
        <source>Overwrite</source>
        <translation>上書き</translation>
    </message>
    <message>
        <location filename="../ui/cel_overwrite_dialog.py" line="88"/>
        <location filename="../ui/cel_overwrite_dialog.py" line="89"/>
        <source>Cancel</source>
        <translation>キャンセル</translation>
    </message>
</context>
<context>
    <name>Colour_Cycling_Panel</name>
    <message>
        <location filename="../ui/colour_cycling_panel.py" line="156"/>
        <source>Colour Cycling</source>
        <extracomment>Milliseconds per cycling tick, derived from the tuning FPS (S12). Emitted with a list of display colours to preview (rotated palette). Emitted with ``(start, end, step)`` when Apply commits the cycle state.</extracomment>
        <translation>カラーサイクリング</translation>
    </message>
    <message>
        <location filename="../ui/colour_cycling_panel.py" line="157"/>
        <source>Colour cycling panel</source>
        <translation>カラーサイクリングパネル</translation>
    </message>
    <message>
        <location filename="../ui/colour_cycling_panel.py" line="158"/>
        <source>Start</source>
        <translation>開始</translation>
    </message>
    <message>
        <location filename="../ui/colour_cycling_panel.py" line="159"/>
        <source>End</source>
        <translation>終了</translation>
    </message>
    <message>
        <location filename="../ui/colour_cycling_panel.py" line="160"/>
        <source>Step</source>
        <translation>ステップ</translation>
    </message>
    <message>
        <location filename="../ui/colour_cycling_panel.py" line="161"/>
        <source>Cycle range start index</source>
        <translation>サイクル範囲の開始インデックス</translation>
    </message>
    <message>
        <location filename="../ui/colour_cycling_panel.py" line="162"/>
        <source>Cycle range end index</source>
        <translation>サイクル範囲の終了インデックス</translation>
    </message>
    <message>
        <location filename="../ui/colour_cycling_panel.py" line="163"/>
        <source>Cycle step</source>
        <translation>サイクルのステップ</translation>
    </message>
    <message>
        <location filename="../ui/colour_cycling_panel.py" line="164"/>
        <source>Play / Stop</source>
        <translation>再生 / 停止</translation>
    </message>
    <message>
        <location filename="../ui/colour_cycling_panel.py" line="165"/>
        <source>Apply</source>
        <translation>適用</translation>
    </message>
</context>
<context>
    <name>Colour_Hub_Menu</name>
    <message>
        <location filename="../ui/colour_hub_menu.py" line="642"/>
        <source>Colour Hub</source>
        <extracomment>Emitted with an RGBA tuple whenever a colour is picked (apply immediately, leg 1 — the live preview stream; never refused, REQ-P3-UI-006 clause 1). Emitted with an RGBA tuple on a COMPLETED pick only — one emission per discrete gesture (a wheel-drag release, a keyboard nudge release, a numeric spin&apos;s editingFinished, a single click on a harmony/shade/tint swatch, or a single click on a Favourites entry). A DOUBLE click / a keyboard activation on either swatch surface adopts instead and never reaches this signal (REQ-IS-UI-019/-020/-022, D-11). The shell (``ui/main_window.py``) uses this to run the active tool at the hub&apos;s anchor pixel as leg 2 (REQ-P3-UI-006 clauses 2-6). Re-emitted when the Favourites model changes (so the shell persists it). Set by the app-wide dismiss filter (below) to the ``timestamp()`` of the RightButton press that just hid this hub, and consumed once by :meth:`consume_dismiss_timestamp`. ``None`` when no dismissal is pending recognition.</extracomment>
        <translation>カラーハブ</translation>
    </message>
    <message>
        <location filename="../ui/colour_hub_menu.py" line="643"/>
        <source>Colour hub</source>
        <translation>カラーハブ</translation>
    </message>
    <message>
        <location filename="../ui/colour_hub_menu.py" line="644"/>
        <source>Add to Favourites</source>
        <translation>お気に入りに追加</translation>
    </message>
    <message>
        <location filename="../ui/colour_hub_menu.py" line="647"/>
        <source>This tool does not paint the active colour, so the colour wheel is hidden here.</source>
        <translation>このツールは現在の色で描画しないため、ここではカラーホイールを表示しません。</translation>
    </message>
</context>
<context>
    <name>Colour_Wheel_Widget</name>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="354"/>
        <location filename="../ui/colour_wheel_widget.py" line="637"/>
        <source>Red channel</source>
        <extracomment>Emitted with the picked :class:`QColor` on any user-initiated change that ADOPTS into the wheel (wheel-pad drag, value slider, numeric entries, and a harmony/shade/tint swatch&apos;s double-click/keyboard activation — never a swatch&apos;s single click). Emitted with a harmony/shade/tint swatch&apos;s own RGBA tuple on a single left click (REQ-IS-UI-020). PAINT-only: the wheel&apos;s own selection is deliberately left unchanged, unlike :attr:`colorPicked`.</extracomment>
        <translation>赤チャンネル</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="357"/>
        <location filename="../ui/colour_wheel_widget.py" line="638"/>
        <source>Green channel</source>
        <translation>緑チャンネル</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="360"/>
        <location filename="../ui/colour_wheel_widget.py" line="639"/>
        <source>Blue channel</source>
        <translation>青チャンネル</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="363"/>
        <location filename="../ui/colour_wheel_widget.py" line="640"/>
        <source>Hue</source>
        <translation>色相</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="366"/>
        <location filename="../ui/colour_wheel_widget.py" line="641"/>
        <source>Saturation</source>
        <translation>彩度</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="369"/>
        <location filename="../ui/colour_wheel_widget.py" line="629"/>
        <location filename="../ui/colour_wheel_widget.py" line="642"/>
        <source>Value</source>
        <translation>明度</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="564"/>
        <source>Current colour %1</source>
        <translation>現在の色 %1</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="627"/>
        <source>Colour wheel picker</source>
        <translation>カラーホイールピッカー</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="630"/>
        <source>Brightness value</source>
        <translation>明度の値</translation>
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
        <translation>16 進カラー</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="644"/>
        <source>Complementary</source>
        <translation>補色</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="645"/>
        <source>Analogous</source>
        <translation>類似色</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="646"/>
        <source>Triadic</source>
        <translation>トライアド</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="647"/>
        <source>Tetradic</source>
        <translation>テトラッド</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="648"/>
        <source>Split-complementary</source>
        <translation>スプリット補色</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="649"/>
        <source>Shades</source>
        <translation>シェード</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="650"/>
        <source>Tints</source>
        <translation>ティント</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="661"/>
        <source>harmony</source>
        <translation>配色</translation>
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
        <translation>コメント</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="118"/>
        <source>Open a shared project before commenting.</source>
        <translation>コメントする前に共有プロジェクトを開いてください。</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="126"/>
        <source>Enter your member id before commenting.</source>
        <translation>コメントする前にメンバー ID を入力してください。</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/comments_panel.py" line="136"/>
        <source>A comment may be at most %n bytes.</source>
        <translation>
            <numerusform>コメントは最大 %n バイトまでです。</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="207"/>
        <source>Resolved</source>
        <translation>解決済み</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="207"/>
        <source>Open</source>
        <translation>未解決</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/comments_panel.py" line="222"/>
        <source>%1 / %n bytes</source>
        <translation>
            <numerusform>%1 / %n バイト</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="234"/>
        <source>Your member id:</source>
        <translation>自分のメンバー ID:</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="235"/>
        <source>e.g. alice</source>
        <translation>例: alice</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="236"/>
        <source>Comment author id</source>
        <translation>コメント作成者 ID</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="238"/>
        <source>Author</source>
        <translation>作成者</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="238"/>
        <source>Comment</source>
        <translation>コメント</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="238"/>
        <source>Status</source>
        <translation>状態</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="240"/>
        <source>Comment thread</source>
        <translation>コメントスレッド</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="241"/>
        <source>Write a comment…</source>
        <translation>コメントを入力…</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="242"/>
        <source>New comment text</source>
        <translation>新しいコメントのテキスト</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="243"/>
        <source>Reply to selected</source>
        <translation>選択項目に返信</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="244"/>
        <source>Reply to the selected comment</source>
        <translation>選択したコメントに返信</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="245"/>
        <source>Add Comment</source>
        <translation>コメントを追加</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="246"/>
        <source>Add the comment</source>
        <translation>このコメントを追加</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="247"/>
        <source>Resolve</source>
        <translation>解決</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="248"/>
        <source>Resolve the selected comment</source>
        <translation>選択したコメントを解決済みにする</translation>
    </message>
    <message>
        <location filename="../ui/comments_panel.py" line="249"/>
        <source>Comment byte count</source>
        <translation>コメントのバイト数</translation>
    </message>
</context>
<context>
    <name>Cursor_Feedback_Overlay</name>
    <message>
        <location filename="../ui/cursor_feedback_overlay.py" line="103"/>
        <location filename="../ui/cursor_feedback_overlay.py" line="160"/>
        <source>Cursor feedback</source>
        <extracomment>Progress fraction (0..1 of FEEDBACK_DURATION_MS) at which the fall to zero begins.</extracomment>
        <translation>カーソルのフィードバック</translation>
    </message>
</context>
<context>
    <name>Dependency_Graph_View</name>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="169"/>
        <source>Dependency cycle detected (graph unchanged): %1</source>
        <extracomment>Item roles: whether a row is a broken edge, and the edge it stands for. The asset in scope (``&quot;&quot;`` = the whole catalog). The kind of the last cycle failure at :meth:`show_edges` (``None`` = none).</extracomment>
        <translation>依存関係の循環を検出しました (グラフは変更されていません): %1</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="202"/>
        <source>Dependencies (depends on)</source>
        <translation>依存先 (依存する対象)</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="208"/>
        <source>Dependents (referenced by)</source>
        <translation>依存元 (参照元)</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="238"/>
        <source>Broken (%1)</source>
        <translation>参照切れ (%1)</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="262"/>
        <source>%1 (%2)</source>
        <translation>%1 (%2)</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="270"/>
        <source>Sprite</source>
        <translation>スプライト</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="271"/>
        <source>Animation</source>
        <translation>アニメーション</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="272"/>
        <source>Tileset</source>
        <translation>タイルセット</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="273"/>
        <source>Tilemap</source>
        <translation>タイルマップ</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="274"/>
        <source>Palette</source>
        <translation>パレット</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="281"/>
        <source>missing target</source>
        <translation>参照先が見つからない</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="283"/>
        <source>changed target</source>
        <translation>参照先が変更されている</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="290"/>
        <source>No broken references</source>
        <translation>参照切れはありません</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="293"/>
        <source>Broken references: %1</source>
        <translation>参照切れ: %1</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="295"/>
        <source>Broken reference summary</source>
        <translation>参照切れの概要</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="299"/>
        <source>Dependency graph</source>
        <translation>依存関係グラフ</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="300"/>
        <source>Asset</source>
        <translation>アセット</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="300"/>
        <source>Status</source>
        <translation>状態</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="301"/>
        <source>Dependency relations</source>
        <translation>依存関係</translation>
    </message>
    <message>
        <location filename="../ui/dependency_graph_view.py" line="302"/>
        <source>Dependency cycle notice</source>
        <translation>依存関係の循環の通知</translation>
    </message>
</context>
<context>
    <name>Document_Transform_Confirm_Dialog</name>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="92"/>
        <source>Confirm Large Transform</source>
        <translation>大規模な変形の確認</translation>
    </message>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="93"/>
        <source>Confirm large document transform dialog</source>
        <translation>大規模なドキュメント変形の確認ダイアログ</translation>
    </message>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="99"/>
        <source>%1 will resample every layer and mask of this document to %2 × %3 px, using up to %4 of memory at once. Proceed?</source>
        <translation>%1 を実行すると、このドキュメントのすべてのレイヤーとマスクが %2 × %3 px にリサンプリングされ、最大 %4 のメモリが同時に使用されます。続行しますか?</translation>
    </message>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="107"/>
        <source>Transform cost summary</source>
        <translation>変形の負荷の概要</translation>
    </message>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="108"/>
        <source>Proceed</source>
        <translation>続行</translation>
    </message>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="109"/>
        <source>Proceed with the transform</source>
        <translation>変形を続行</translation>
    </message>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="110"/>
        <source>Cancel</source>
        <translation>キャンセル</translation>
    </message>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="111"/>
        <source>Cancel the transform</source>
        <translation>変形をキャンセル</translation>
    </message>
</context>
<context>
    <name>Document_Transform_Progress_Dialog</name>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="197"/>
        <source>Transforming Document</source>
        <extracomment>Emitted when the user asks to stop — via the button, Escape, or the window&apos;s close control. The caller (the runner) decides what &quot;stop&quot; means; this dialog only reports the request.</extracomment>
        <translation>ドキュメントを変形中</translation>
    </message>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="198"/>
        <source>Document transform progress dialog</source>
        <translation>ドキュメント変形の進行状況ダイアログ</translation>
    </message>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="199"/>
        <source>%1…</source>
        <translation>%1…</translation>
    </message>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="200"/>
        <source>Transform operation in progress</source>
        <translation>変形処理を実行中</translation>
    </message>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="201"/>
        <source>Transform progress</source>
        <translation>変形の進行状況</translation>
    </message>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="202"/>
        <source>Cancel</source>
        <translation>キャンセル</translation>
    </message>
    <message>
        <location filename="../ui/document_transform_dialogs.py" line="203"/>
        <source>Cancel the transform</source>
        <translation>変形をキャンセル</translation>
    </message>
</context>
<context>
    <name>Document_View</name>
    <message>
        <location filename="../ui/multi_view.py" line="119"/>
        <source>Document view {0}</source>
        <extracomment>Per-wheel-notch zoom step for an extra view (independent of the primary view). Emitted with the picked RGBA tuple when a plain wheel notch travels the shared Favourites cursor (REQ-IS-UI-008, D-16 — this surface is a navigate-only view of the SAME live document scene as the primary Canvas_View, so the active colour it sets is real document context). The persisted Favourites model bound via :meth:`set_favourites_model`; ``None`` until the shell binds one.</extracomment>
        <translation>ドキュメントビュー {0}</translation>
    </message>
    <message>
        <location filename="../ui/multi_view.py" line="123"/>
        <source>An extra synced view of the same document (independent zoom/pan)</source>
        <translation>同じドキュメントの追加の同期ビュー (ズームとパンは独立)</translation>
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
        <translation>ドキュメント全体</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="301"/>
        <source>Animated GIF (*.gif)</source>
        <translation>アニメーション GIF (*.gif)</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="303"/>
        <source>PNG image (*.png)</source>
        <translation>PNG 画像 (*.png)</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="305"/>
        <source>Export To</source>
        <translation>エクスポート先</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="313"/>
        <source>Export</source>
        <translation>エクスポート</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="314"/>
        <source>Format</source>
        <translation>形式</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="315"/>
        <location filename="../ui/export_dialog.py" line="343"/>
        <source>Engine preset</source>
        <translation>エンジンプリセット</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="316"/>
        <source>Destination</source>
        <translation>保存先</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="317"/>
        <source>Browse…</source>
        <translation>参照…</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="318"/>
        <source>Also add to the asset library</source>
        <translation>アセットライブラリにも追加</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="320"/>
        <source>PNG image</source>
        <translation>PNG 画像</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="321"/>
        <source>Animated GIF</source>
        <translation>アニメーション GIF</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="322"/>
        <source>Sprite sheet</source>
        <translation>スプライトシート</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="323"/>
        <source>Texture atlas</source>
        <translation>テクスチャアトラス</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="324"/>
        <source>None</source>
        <translation>なし</translation>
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
        <translation>最初のフレームを統合した PNG 画像としてエクスポートします。</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="331"/>
        <source>Frames</source>
        <translation>フレーム</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="332"/>
        <source>Loop count</source>
        <translation>ループ回数</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="333"/>
        <source>Loop count (0 = loop forever).</source>
        <translation>ループ回数 (0 = 無限にループ)。</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="334"/>
        <source>Columns</source>
        <translation>列数</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="335"/>
        <location filename="../ui/export_dialog.py" line="337"/>
        <source>Padding (px)</source>
        <translation>パディング (px)</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="336"/>
        <location filename="../ui/export_dialog.py" line="339"/>
        <source>Write JSON metadata</source>
        <translation>JSON メタデータを書き出す</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="338"/>
        <source>Max dimension (px)</source>
        <translation>最大サイズ (px)</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="342"/>
        <source>Export format</source>
        <translation>エクスポート形式</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="344"/>
        <source>Destination path</source>
        <translation>保存先のパス</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="345"/>
        <source>Browse for destination</source>
        <translation>保存先を参照</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="347"/>
        <source>Also add this export to the asset library</source>
        <translation>このエクスポートをアセットライブラリにも追加</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="349"/>
        <source>GIF frame source</source>
        <translation>GIF のフレームの取得元</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="350"/>
        <source>GIF loop count</source>
        <translation>GIF のループ回数</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="351"/>
        <source>Sprite-sheet columns</source>
        <translation>スプライトシートの列数</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="352"/>
        <source>Sprite-sheet padding</source>
        <translation>スプライトシートのパディング</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="353"/>
        <source>Write sprite-sheet JSON</source>
        <translation>スプライトシートの JSON を書き出す</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="354"/>
        <source>Atlas padding</source>
        <translation>アトラスのパディング</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="355"/>
        <source>Atlas max dimension</source>
        <translation>アトラスの最大サイズ</translation>
    </message>
    <message>
        <location filename="../ui/export_dialog.py" line="356"/>
        <source>Write atlas JSON</source>
        <translation>アトラスの JSON を書き出す</translation>
    </message>
</context>
<context>
    <name>Extract_Palette_Dialog</name>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="130"/>
        <source>Choose Image</source>
        <extracomment>Extraction method tokens carried in the method combo&apos;s item data.</extracomment>
        <translation>画像を選択</translation>
    </message>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="132"/>
        <source>Images (*.png *.jpg *.jpeg *.bmp *.gif)</source>
        <translation>画像 (*.png *.jpg *.jpeg *.bmp *.gif)</translation>
    </message>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="139"/>
        <location filename="../ui/extract_palette_dialog.py" line="158"/>
        <source>Extract Palette</source>
        <translation>パレットを抽出</translation>
    </message>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="139"/>
        <source>Could not load the image.</source>
        <translation>画像を読み込めませんでした。</translation>
    </message>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="169"/>
        <source>Extract Palette from Image</source>
        <translation>画像からパレットを抽出</translation>
    </message>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="170"/>
        <source>Extract palette dialog</source>
        <translation>パレット抽出ダイアログ</translation>
    </message>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="171"/>
        <source>Choose Image…</source>
        <translation>画像を選択…</translation>
    </message>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="172"/>
        <source>No image chosen</source>
        <translation>画像が選択されていません</translation>
    </message>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="173"/>
        <source>Colours (N)</source>
        <translation>色数 (N)</translation>
    </message>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="174"/>
        <source>Method</source>
        <translation>方法</translation>
    </message>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="175"/>
        <source>Number of colours</source>
        <translation>色数</translation>
    </message>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="176"/>
        <source>Extraction method</source>
        <translation>抽出方法</translation>
    </message>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="177"/>
        <source>Median cut (fast)</source>
        <translation>メディアンカット (高速)</translation>
    </message>
    <message>
        <location filename="../ui/extract_palette_dialog.py" line="178"/>
        <source>K-means (higher quality)</source>
        <translation>K-means (高品質)</translation>
    </message>
</context>
<context>
    <name>Failure_Messages</name>
    <message>
        <location filename="../ui/failure_messages.py" line="151"/>
        <source>The operation timed out.</source>
        <extracomment>The most links of a chain read; a longer chain is read only this far.</extracomment>
        <translation>操作がタイムアウトしました。</translation>
    </message>
    <message>
        <location filename="../ui/failure_messages.py" line="155"/>
        <source>The connection failed.</source>
        <translation>接続に失敗しました。</translation>
    </message>
    <message>
        <location filename="../ui/failure_messages.py" line="157"/>
        <source>The file or folder could not be found.</source>
        <translation>ファイルまたはフォルダーが見つかりませんでした。</translation>
    </message>
    <message>
        <location filename="../ui/failure_messages.py" line="161"/>
        <source>Access to the file or folder was denied.</source>
        <translation>ファイルまたはフォルダーへのアクセスが拒否されました。</translation>
    </message>
    <message>
        <location filename="../ui/failure_messages.py" line="165"/>
        <source>A value was not valid for this operation.</source>
        <translation>この操作では無効な値が指定されました。</translation>
    </message>
    <message>
        <location filename="../ui/failure_messages.py" line="168"/>
        <source>The operation could not be completed.</source>
        <translation>操作を完了できませんでした。</translation>
    </message>
</context>
<context>
    <name>Favourites_Panel</name>
    <message>
        <location filename="../ui/colour_hub_menu.py" line="279"/>
        <source>Favourites</source>
        <extracomment>Edge of a Favourites swatch icon, px (presentation-only sizing). Keys that nudge the wheel pad&apos;s hue/saturation (``_WheelPad.keyPressEvent``); a KeyRelease for one of these is a discrete, already-completed pick (REQ-P3- UI-006 leg 2), unlike Tab/other keys the pad never acts on. Single left click on a favourite — paint that colour, leave the wheel alone. Double left click / Enter / Return on a favourite — adopt that colour into the wheel, paint nothing. Deprecated alias of :attr:`favouriteActivated`, kept for pre-2026-08-31 callers of the pre-split single ``favouriteChosen`` signal. Emitted alongside :attr:`favouriteActivated` ONLY — never alongside :attr:`favouritePicked`, so it never resurrects the fused-gesture defect this split fixes (REQ-IS-UI-019). New code should connect :attr:`favouritePicked` / :attr:`favouriteActivated` directly. Emitted whenever the underlying model is mutated (so the shell persists it).</extracomment>
        <translation>お気に入り</translation>
    </message>
    <message>
        <location filename="../ui/colour_hub_menu.py" line="280"/>
        <source>Favourites panel</source>
        <translation>お気に入りパネル</translation>
    </message>
    <message>
        <location filename="../ui/colour_hub_menu.py" line="281"/>
        <source>Favourite colours</source>
        <translation>お気に入りの色</translation>
    </message>
    <message>
        <location filename="../ui/colour_hub_menu.py" line="282"/>
        <source>Remove</source>
        <translation>削除</translation>
    </message>
    <message>
        <location filename="../ui/colour_hub_menu.py" line="283"/>
        <source>Move Up</source>
        <translation>上へ移動</translation>
    </message>
    <message>
        <location filename="../ui/colour_hub_menu.py" line="284"/>
        <source>Move Down</source>
        <translation>下へ移動</translation>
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
        <translation>(名前なし)</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="317"/>
        <location filename="../ui/frame_tags_panel.py" line="323"/>
        <location filename="../ui/frame_tags_panel.py" line="394"/>
        <source>Add Tag</source>
        <translation>タグを追加</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="346"/>
        <location filename="../ui/frame_tags_panel.py" line="352"/>
        <location filename="../ui/frame_tags_panel.py" line="395"/>
        <source>Edit Tag</source>
        <translation>タグを編集</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="363"/>
        <location filename="../ui/frame_tags_panel.py" line="396"/>
        <source>Remove Tag</source>
        <translation>タグを削除</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="388"/>
        <source>Frame tags panel</source>
        <translation>フレームタグパネル</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="389"/>
        <source>Tag actions</source>
        <translation>タグ操作</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="390"/>
        <source>Frame tags</source>
        <translation>フレームタグ</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="392"/>
        <source>Named animations; double-click to edit</source>
        <translation>名前付きアニメーション (ダブルクリックで編集)</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="397"/>
        <source>Play Tag</source>
        <translation>タグを再生</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="399"/>
        <source>Play the selected tag as its own animation</source>
        <translation>選択したタグを単独のアニメーションとして再生</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="401"/>
        <source>Play tag</source>
        <translation>タグを再生</translation>
    </message>
</context>
<context>
    <name>Guide_Logo_Switch_Widget</name>
    <message>
        <location filename="../ui/guide_logo_switch.py" line="121"/>
        <source>Switch the pixel font for the guide&apos;s pages</source>
        <extracomment>Accessible name of the switch; screen readers announce it.</extracomment>
        <translation>ガイドのページで使うピクセルフォントを切り替える</translation>
    </message>
</context>
<context>
    <name>Integrity_Notices</name>
    <message>
        <location filename="../ui/integrity_notices.py" line="55"/>
        <source>Last Layer in Frame</source>
        <translation>フレームの最後のレイヤー</translation>
    </message>
    <message>
        <location filename="../ui/integrity_notices.py" line="56"/>
        <source>Every frame needs at least one layer that is not a group, so this change was not made.</source>
        <translation>どのフレームにもグループではないレイヤーが少なくとも 1 つ必要なため、この変更は行われませんでした。</translation>
    </message>
    <message>
        <location filename="../ui/integrity_notices.py" line="77"/>
        <source>The project could not be opened again in its current state, so it was not saved.</source>
        <translation>現在の状態ではプロジェクトを再度開くことができないため、保存されませんでした。</translation>
    </message>
    <message>
        <location filename="../ui/integrity_notices.py" line="85"/>
        <source>Could not save %1:
%2</source>
        <translation>%1 を保存できませんでした:
%2</translation>
    </message>
    <message>
        <location filename="../ui/integrity_notices.py" line="91"/>
        <source>Save Failed</source>
        <translation>保存に失敗しました</translation>
    </message>
    <message>
        <location filename="../ui/integrity_notices.py" line="110"/>
        <source>Replace File?</source>
        <translation>ファイルを置き換えますか?</translation>
    </message>
    <message>
        <location filename="../ui/integrity_notices.py" line="112"/>
        <source>The project will be saved as %1, which already exists. Do you want to replace it?</source>
        <translation>プロジェクトは %1 として保存されますが、このファイルは既に存在します。置き換えますか?</translation>
    </message>
    <message>
        <location filename="../ui/integrity_notices.py" line="119"/>
        <source>Replace</source>
        <translation>置き換え</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/integrity_notices.py" line="145"/>
        <source>The masks of these %n groups did not match the canvas size and were removed:
%1</source>
        <translation>
            <numerusform>%n 個のグループのマスクは、キャンバスサイズと一致しなかったため削除されました:
%1</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/integrity_notices.py" line="166"/>
        <source>Group Mask Removed</source>
        <translation>グループのマスクを削除しました</translation>
    </message>
    <message>
        <location filename="../ui/integrity_notices.py" line="182"/>
        <source>The map has %1 tile layers, more than the limit of %2.</source>
        <translation>マップには %1 個のタイルレイヤーがあり、上限の %2 個を超えています。</translation>
    </message>
    <message>
        <location filename="../ui/integrity_notices.py" line="198"/>
        <source>%1 had been renamed, moved or deleted, so the project was saved again in the same folder.</source>
        <translation>%1 は名前が変更されたか、移動または削除されていたため、プロジェクトを同じフォルダーに保存し直しました。</translation>
    </message>
    <message>
        <location filename="../ui/integrity_notices.py" line="205"/>
        <source>File Saved Again</source>
        <translation>ファイルを保存し直しました</translation>
    </message>
</context>
<context>
    <name>Iso_Grid_Dialog</name>
    <message>
        <location filename="../ui/iso_grid_dialog.py" line="122"/>
        <source>Configure Isometric Grid</source>
        <extracomment>Sane bounds for the ``W:H`` tile ratio field (2:1 dimetric default is 2.0; true-iso is ~1.732). Not a lattice geometry decision — just a widget bound keeping the field away from non-finite/degenerate input before it ever reaches ``IsoGridConfig`` validation (S12).</extracomment>
        <translation>アイソメトリックグリッドを設定</translation>
    </message>
    <message>
        <location filename="../ui/iso_grid_dialog.py" line="123"/>
        <source>Tile width</source>
        <translation>タイルの幅</translation>
    </message>
    <message>
        <location filename="../ui/iso_grid_dialog.py" line="124"/>
        <source>Tile ratio (W:H)</source>
        <translation>タイルの比率 (W:H)</translation>
    </message>
    <message>
        <location filename="../ui/iso_grid_dialog.py" line="125"/>
        <source>Origin X</source>
        <translation>原点 X</translation>
    </message>
    <message>
        <location filename="../ui/iso_grid_dialog.py" line="126"/>
        <source>Origin Y</source>
        <translation>原点 Y</translation>
    </message>
    <message>
        <location filename="../ui/iso_grid_dialog.py" line="127"/>
        <source>Isometric tile width</source>
        <translation>アイソメトリックのタイル幅</translation>
    </message>
    <message>
        <location filename="../ui/iso_grid_dialog.py" line="128"/>
        <source>Isometric tile ratio</source>
        <translation>アイソメトリックのタイル比率</translation>
    </message>
    <message>
        <location filename="../ui/iso_grid_dialog.py" line="129"/>
        <source>Isometric grid origin X</source>
        <translation>アイソメトリックグリッドの原点 X</translation>
    </message>
    <message>
        <location filename="../ui/iso_grid_dialog.py" line="130"/>
        <source>Isometric grid origin Y</source>
        <translation>アイソメトリックグリッドの原点 Y</translation>
    </message>
    <message>
        <location filename="../ui/iso_grid_dialog.py" line="133"/>
        <source>OK</source>
        <translation>OK</translation>
    </message>
    <message>
        <location filename="../ui/iso_grid_dialog.py" line="136"/>
        <source>Cancel</source>
        <translation>キャンセル</translation>
    </message>
</context>
<context>
    <name>Layer_Panel</name>
    <message>
        <location filename="../ui/layer_panel.py" line="446"/>
        <source>Normal</source>
        <extracomment>Emitted with the selected node (``Layer`` / ``LayerGroup`` / ``None``). Emitted ``(enabled, node)`` when the mask-edit target changes: the toggle flips or another node is selected (route paint to that node&apos;s mask). Emitted when a mask attach/remove/edit is refused because the target node is locked (D-05); the shell surfaces a &quot;layer is locked&quot; notice.</extracomment>
        <translation>通常</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="447"/>
        <source>Multiply</source>
        <translation>乗算</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="448"/>
        <source>Screen</source>
        <translation>スクリーン</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="449"/>
        <source>Overlay</source>
        <translation>オーバーレイ</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="450"/>
        <source>Darken</source>
        <translation>比較（暗）</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="451"/>
        <source>Lighten</source>
        <translation>比較（明）</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="452"/>
        <source>Colour Dodge</source>
        <translation>覆い焼きカラー</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="453"/>
        <source>Colour Burn</source>
        <translation>焼き込みカラー</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="454"/>
        <source>Hard Light</source>
        <translation>ハードライト</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="455"/>
        <source>Soft Light</source>
        <translation>ソフトライト</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="456"/>
        <source>Difference</source>
        <translation>差</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="457"/>
        <source>Exclusion</source>
        <translation>除外</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="656"/>
        <source>Layer</source>
        <translation>レイヤー</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="660"/>
        <location filename="../ui/layer_panel.py" line="892"/>
        <source>Add Layer</source>
        <translation>レイヤーを追加</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="676"/>
        <location filename="../ui/layer_panel.py" line="893"/>
        <source>Remove Layer</source>
        <translation>レイヤーを削除</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="689"/>
        <location filename="../ui/layer_panel.py" line="894"/>
        <source>Duplicate Layer</source>
        <translation>レイヤーを複製</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="698"/>
        <location filename="../ui/layer_panel.py" line="895"/>
        <source>Group</source>
        <translation>グループ</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="702"/>
        <source>Group Layers</source>
        <translation>レイヤーをグループ化</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="714"/>
        <source>Ungroup Layers</source>
        <translation>レイヤーのグループ解除</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="735"/>
        <location filename="../ui/layer_panel.py" line="880"/>
        <location filename="../ui/layer_panel.py" line="900"/>
        <source>Add Mask</source>
        <translation>マスクを追加</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="742"/>
        <location filename="../ui/layer_panel.py" line="880"/>
        <source>Remove Mask</source>
        <translation>マスクを削除</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="766"/>
        <source>Toggle Reference</source>
        <translation>リファレンスを切り替え</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="776"/>
        <source>Smart</source>
        <translation>スマート</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="780"/>
        <source>Create Smart Layer</source>
        <translation>スマートレイヤーを作成</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="837"/>
        <source>Move Layer</source>
        <translation>レイヤーを移動</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="886"/>
        <source>Layers panel</source>
        <translation>レイヤーパネル</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="887"/>
        <source>Layer actions</source>
        <translation>レイヤー操作</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="888"/>
        <source>Layer tree</source>
        <translation>レイヤーツリー</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="890"/>
        <source>Layers top-to-bottom; drag to reorder or re-parent</source>
        <translation>レイヤーを上から下の順に表示 (ドラッグで並べ替え・親を変更)</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="896"/>
        <source>Ungroup</source>
        <translation>グループ解除</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="897"/>
        <source>Edit Mask</source>
        <translation>マスクを編集</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="898"/>
        <source>Reference</source>
        <translation>リファレンス</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="899"/>
        <source>Smart Layer</source>
        <translation>スマートレイヤー</translation>
    </message>
</context>
<context>
    <name>Macro_Controls</name>
    <message>
        <location filename="../ui/macro_controls.py" line="145"/>
        <source>Running…</source>
        <extracomment>``(Macro, label)`` — the host should replay this macro on the active document (as one undoable grouped command, REQ-P8-UI-002). ``(recording,)`` — recording started / stopped (view state, not undoable). The user asked to cancel the in-flight automation run (C-07); the host relays this to ``Automation_Controller.cancel()``.</extracomment>
        <translation>実行中…</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="147"/>
        <source>Done</source>
        <translation>完了</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="148"/>
        <source>Idle</source>
        <translation>待機中</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="193"/>
        <source>Macro Error</source>
        <translation>マクロエラー</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/macro_controls.py" line="201"/>
        <source>Recording %1 (%n steps)</source>
        <translation>
            <numerusform>%1 を記録中 (%n ステップ)</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="223"/>
        <source>Macro</source>
        <translation>マクロ</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="241"/>
        <source>Save Macro</source>
        <translation>マクロを保存</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="243"/>
        <location filename="../ui/macro_controls.py" line="269"/>
        <source>Macro files (*%1)</source>
        <translation>マクロファイル (*%1)</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="252"/>
        <source>Save Macro Failed</source>
        <translation>マクロの保存に失敗しました</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="267"/>
        <source>Load Macro</source>
        <translation>マクロを読み込み</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="278"/>
        <source>Load Macro Failed</source>
        <translation>マクロの読み込みに失敗しました</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/macro_controls.py" line="313"/>
        <source>Recording… %n steps captured</source>
        <translation>
            <numerusform>記録中… %n ステップを取得済み</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="316"/>
        <source>Not recording</source>
        <translation>記録していません</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="320"/>
        <source>Stop Recording</source>
        <translation>記録を停止</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="320"/>
        <source>Record Macro</source>
        <translation>マクロを記録</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="322"/>
        <source>Replay</source>
        <translation>再生</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="323"/>
        <source>Save…</source>
        <translation>保存…</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="324"/>
        <source>Load…</source>
        <translation>読み込み…</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="325"/>
        <source>Remove</source>
        <translation>削除</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="326"/>
        <source>Cancel</source>
        <translation>キャンセル</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="327"/>
        <source>Macro controls</source>
        <translation>マクロのコントロール</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="328"/>
        <source>Record or stop a macro</source>
        <translation>マクロの記録を開始または停止</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="329"/>
        <source>Macro recording status</source>
        <translation>マクロ記録の状態</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="330"/>
        <source>Recorded and loaded macros</source>
        <translation>記録済みおよび読み込み済みのマクロ</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="331"/>
        <source>Replay the selected macro</source>
        <translation>選択したマクロを再生</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="332"/>
        <source>Save the selected macro</source>
        <translation>選択したマクロを保存</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="333"/>
        <source>Load a macro from a file</source>
        <translation>ファイルからマクロを読み込む</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="334"/>
        <source>Remove the selected macro</source>
        <translation>選択したマクロを削除</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="335"/>
        <source>Cancel the running automation</source>
        <translation>実行中の自動化をキャンセル</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="337"/>
        <source>Stops the in-flight automation run; enabled only while busy.</source>
        <translation>実行中の自動化を停止します。処理中のみ有効です。</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="339"/>
        <source>Progress</source>
        <translation>進行状況</translation>
    </message>
    <message>
        <location filename="../ui/macro_controls.py" line="340"/>
        <source>Macro replay progress</source>
        <translation>マクロ再生の進行状況</translation>
    </message>
</context>
<context>
    <name>Main_Window</name>
    <message>
        <location filename="../ui/main_window.py" line="1455"/>
        <location filename="../ui/main_window.py" line="6234"/>
        <source>&amp;Undo</source>
        <extracomment>Emitted when &quot;Use system font&quot; changes (stored here; the font itself is switched by the listener that owns it). Emitted when &quot;Pixel-perfect interface&quot; changes (stored here; it takes effect at the next launch). Live mirror-centre override from the Symmetry_Panel (D-28/CF-93); ``None`` keeps the shipped canvas-centre default. The list the bundle import in progress fills with the groups whose mask it left out; read only when that import succeeds. The DSL ops of the in-flight automation run (recorded into a macro on success if recording is active); ``None`` for a macro replay (a replay is not itself re-recorded). True while an in-session timelapse playback holds the active tab&apos;s canvas + the shared undo/redo actions read-only (REQ-P9-UI-016); see ``_on_timelapse_playback_lock_changed``. The cloud project id last saved to / opened from (drives version browse). D-13: the most recently fetched remote version list (cached from the last &quot;open_list&quot;/&quot;versions&quot;/&quot;save&quot; result) — feeds the read-only ``compute_sync_state`` for the Cloud menu status line and the version browser, without a network round trip on every tab switch. D-13: the version id of a restore/recover in flight, consumed once the reconstructed document lands in its new tab (see ``_on_cloud_succeeded``). The list the restore/recover job in flight fills with the groups whose mask it left out; a new one per operation, read only on its success. Live-cursor overlays are per-tab (attached in _create_tab_aids); toggled on connect. The local member id broadcast with presence (never a token).</extracomment>
        <translation>元に戻す</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="1457"/>
        <location filename="../ui/main_window.py" line="6235"/>
        <source>&amp;Redo</source>
        <translation>やり直す</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="2394"/>
        <source>Untitled</source>
        <translation>無題</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3084"/>
        <source>Add Frame</source>
        <translation>フレームを追加</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3453"/>
        <source>Unsaved Changes</source>
        <translation>未保存の変更</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3456"/>
        <source>The current document has unsaved changes. Save it before opening the dropped project?</source>
        <translation>現在のドキュメントには未保存の変更があります。ドロップされたプロジェクトを開く前に保存しますか?</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3461"/>
        <source>Save</source>
        <translation>保存</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3463"/>
        <source>Discard</source>
        <translation>破棄</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3465"/>
        <source>Cancel</source>
        <translation>キャンセル</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3498"/>
        <source>Load Palette</source>
        <translation>パレットを読み込み</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="2651"/>
        <source>Save Project</source>
        <translation>プロジェクトを保存</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="2653"/>
        <location filename="../ui/main_window.py" line="4608"/>
        <source>Pixel projects (*%1)</source>
        <translation>ピクセルプロジェクト (*%1)</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3526"/>
        <source>Unsupported file type: %1</source>
        <translation>サポートされていないファイル形式です: %1</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3537"/>
        <source>Layer is locked.</source>
        <translation>レイヤーはロックされています。</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3570"/>
        <source>This is the last remaining frame; a document must keep at least one.</source>
        <translation>これは最後のフレームです。ドキュメントには少なくとも 1 つのフレームが必要です。</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3583"/>
        <source>Click was outside the document.</source>
        <translation>ドキュメントの外側がクリックされました。</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3596"/>
        <source>This layer cannot be edited directly.</source>
        <translation>このレイヤーは直接編集できません。</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3609"/>
        <source>No change: the colour already matched.</source>
        <translation>変更なし: 色はすでに一致していました。</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3622"/>
        <source>No tileset bound to this tilemap yet.</source>
        <translation>このタイルマップには、まだタイルセットが関連付けられていません。</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3634"/>
        <source>Select a tile first.</source>
        <translation>先にタイルを選択してください。</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3641"/>
        <source>Open a document before loading a palette.</source>
        <translation>パレットを読み込む前にドキュメントを開いてください。</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3649"/>
        <source>Import Failed</source>
        <translation>インポートに失敗しました</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3650"/>
        <source>Could not import %1:
%2</source>
        <translation>%1 をインポートできませんでした:
%2</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3668"/>
        <source>Open Failed</source>
        <translation>開くことに失敗しました</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3669"/>
        <source>Could not open %1:
%2</source>
        <translation>%1 を開けませんでした:
%2</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3793"/>
        <source>Copying selection — release, Enter to commit, Esc to cancel</source>
        <extracomment>Incoming tool ids that discard the active selection on entry (REQ-IS-UI-029). Re-activating an already-active selection tool is included deliberately, so it doubles as a start-fresh gesture — an assumption, flagged and cheap to reverse. Every other incoming tool leaves the selection untouched, so mask-constrained drawing (REQ-P2-LOGIC-006) survives a tool switch.</extracomment>
        <translation>選択範囲をコピー中 — ボタンを離し、Enter キーで確定、Esc キーでキャンセル</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3798"/>
        <source>Moving selection — hold Ctrl to copy; Enter to commit, Esc to cancel</source>
        <translation>選択範囲を移動中 — Ctrl キーを押したままでコピー、Enter キーで確定、Esc キーでキャンセル</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3909"/>
        <source>Add Shade Ramp</source>
        <translation>カラーランプを追加</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3929"/>
        <location filename="../ui/main_window.py" line="3939"/>
        <source>Constrain to Palette</source>
        <translation>パレットに制限</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3960"/>
        <location filename="../ui/main_window.py" line="3971"/>
        <location filename="../ui/main_window.py" line="6258"/>
        <source>Colour Cycling</source>
        <translation>カラーサイクリング</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3961"/>
        <source>Colour cycling applies to indexed documents.</source>
        <translation>カラーサイクリングはインデックスカラーのドキュメントに適用されます。</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3981"/>
        <source>Colour Cycle</source>
        <translation>カラーサイクリング</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="3999"/>
        <source>Extract Palette</source>
        <translation>パレットを抽出</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4010"/>
        <location filename="../ui/main_window.py" line="4030"/>
        <location filename="../ui/main_window.py" line="4040"/>
        <source>Palette Swap</source>
        <translation>パレットスワップ</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4011"/>
        <source>Palette swap applies to indexed documents.</source>
        <translation>パレットスワップはインデックスカラーのドキュメントに適用されます。</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4065"/>
        <location filename="../ui/main_window.py" line="4075"/>
        <source>Convert to Indexed</source>
        <translation>インデックスカラーに変換</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4097"/>
        <location filename="../ui/main_window.py" line="4107"/>
        <source>Convert to RGBA</source>
        <translation>RGBA に変換</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4235"/>
        <source>Register Selection</source>
        <translation>選択範囲を登録</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4328"/>
        <source>Choose a new folder for the imported project</source>
        <translation>インポートしたプロジェクトの新しいフォルダーを選択</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4337"/>
        <source>&quot;%1&quot; already exists. Choose a name for a new folder.</source>
        <translation>“%1” は既に存在します。新しいフォルダーの名前を選択してください。</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4364"/>
        <source>Imported Project</source>
        <translation>インポートしたプロジェクト</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4606"/>
        <source>Open Project</source>
        <translation>プロジェクトを開く</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4637"/>
        <source>Cloud project name:</source>
        <translation>クラウドプロジェクト名:</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4642"/>
        <source>Enter a project name.</source>
        <translation>プロジェクト名を入力してください。</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4651"/>
        <source>Connect to a cloud provider first.</source>
        <translation>先にクラウドプロバイダーに接続してください。</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4685"/>
        <source>Cloud status: —</source>
        <translation>クラウドの状態: —</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4693"/>
        <source>Cloud status: Up to date</source>
        <translation>クラウドの状態: 最新</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4695"/>
        <source>Cloud status: Not yet saved to cloud</source>
        <translation>クラウドの状態: クラウドに未保存</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4697"/>
        <source>Cloud status: Newer version in cloud</source>
        <translation>クラウドの状態: クラウドに新しいバージョンあり</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4698"/>
        <source>Cloud status: Diverged</source>
        <translation>クラウドの状態: 分岐</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4704"/>
        <source>Real-time</source>
        <translation>リアルタイム</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4707"/>
        <location filename="../ui/main_window.py" line="4948"/>
        <source>Open a document first.</source>
        <translation>先にドキュメントを開いてください。</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4709"/>
        <source>Your member id:</source>
        <translation>自分のメンバー ID:</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4746"/>
        <source>Real-time. {msg}</source>
        <translation>リアルタイム。{msg}</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4748"/>
        <source>Real-time: {msg}</source>
        <translation>リアルタイム: {msg}</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4932"/>
        <source>Merge</source>
        <translation>マージ</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4943"/>
        <source>Save to Cloud</source>
        <translation>クラウドに保存</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4965"/>
        <source>Open from Cloud</source>
        <translation>クラウドから開く</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="4983"/>
        <location filename="../ui/main_window.py" line="5112"/>
        <source>Cloud Version History</source>
        <translation>クラウドのバージョン履歴</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5078"/>
        <source>Saved to cloud.</source>
        <translation>クラウドに保存しました。</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5085"/>
        <source>Cloud Project</source>
        <translation>クラウドプロジェクト</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5087"/>
        <source>Recovered</source>
        <translation>復旧済み</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5095"/>
        <source>Restored from cloud.</source>
        <translation>クラウドから復元しました。</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5113"/>
        <source>No versions found for this project.</source>
        <translation>このプロジェクトのバージョンが見つかりません。</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5147"/>
        <source>Cloud</source>
        <translation>クラウド</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5273"/>
        <source>Clear Selection</source>
        <translation>選択範囲を消去</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5388"/>
        <source>Flip Horizontal</source>
        <translation>左右反転</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5391"/>
        <source>Flip Vertical</source>
        <translation>上下反転</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5395"/>
        <source>Rotate 90° CW</source>
        <translation>90° 時計回りに回転</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5400"/>
        <source>Rotate 90° CCW</source>
        <translation>90° 反時計回りに回転</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5421"/>
        <location filename="../ui/main_window.py" line="5426"/>
        <location filename="../ui/main_window.py" line="5434"/>
        <location filename="../ui/main_window.py" line="5445"/>
        <location filename="../ui/main_window.py" line="5452"/>
        <source>Scale Canvas</source>
        <translation>キャンバスを拡大縮小</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5481"/>
        <location filename="../ui/main_window.py" line="5486"/>
        <source>Canvas Size</source>
        <translation>キャンバスサイズ</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5508"/>
        <source>Rotate (RotSprite)</source>
        <translation>回転 (RotSprite)</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5732"/>
        <source>Pixel-perfect interface: the change applies the next time the application starts.</source>
        <translation>ピクセルパーフェクトインターフェイス: 変更は次回アプリケーションを起動したときに適用されます。</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5860"/>
        <location filename="../ui/main_window.py" line="5871"/>
        <source>Open Tileset Image</source>
        <translation>タイルセット画像を開く</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5862"/>
        <source>Images (*.png *.jpg *.jpeg *.bmp *.gif)</source>
        <translation>画像 (*.png *.jpg *.jpeg *.bmp *.gif)</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5886"/>
        <source>New Tileset</source>
        <translation>新しいタイルセット</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5896"/>
        <source>Add Tileset</source>
        <translation>タイルセットを追加</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5906"/>
        <location filename="../ui/main_window.py" line="5957"/>
        <source>Attach Tileset</source>
        <translation>タイルセットを関連付け</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5919"/>
        <source>Tilemap</source>
        <translation>タイルマップ</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5922"/>
        <source>Layer 1</source>
        <translation>レイヤー 1</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5929"/>
        <source>Add Tilemap</source>
        <translation>タイルマップを追加</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5949"/>
        <source>Import Tilemap</source>
        <translation>タイルマップをインポート</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5981"/>
        <source>Export Tiled Map</source>
        <translation>Tiled マップをエクスポート</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="5982"/>
        <source>There is no tilemap to export.</source>
        <translation>エクスポートするタイルマップがありません。</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6010"/>
        <source>Exporting…</source>
        <translation>エクスポート中…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6015"/>
        <source>Exporting %1 of %2…</source>
        <translation>%2 件中 %1 件をエクスポート中…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6058"/>
        <source>Export Failed</source>
        <translation>エクスポートに失敗しました</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/main_window.py" line="6060"/>
        <source>%n export target(s) failed:
%2</source>
        <translation>
            <numerusform>%n 件のエクスポート先で失敗しました:
%2</numerusform>
        </translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/main_window.py" line="6068"/>
        <source>Export complete (%n file(s)).</source>
        <translation>
            <numerusform>エクスポートが完了しました (%n ファイル)。</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6118"/>
        <source>Automation</source>
        <translation>自動化</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6140"/>
        <source>Automation Error</source>
        <translation>自動化エラー</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6158"/>
        <source>Running automation…</source>
        <translation>自動化を実行中…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6204"/>
        <source>Assistant edit</source>
        <translation>アシスタントによる編集</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6246"/>
        <source>PixelArt Creator</source>
        <translation>PixelArt Creator</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6248"/>
        <source>Tools</source>
        <translation>ツール</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6249"/>
        <source>Palette</source>
        <translation>パレット</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6250"/>
        <source>Symmetry</source>
        <translation>対称</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6251"/>
        <source>Layers</source>
        <translation>レイヤー</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6252"/>
        <source>Timeline</source>
        <translation>タイムライン</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6253"/>
        <source>Onion Skin</source>
        <translation>オニオンスキン</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6254"/>
        <source>Frame Tags</source>
        <translation>フレームタグ</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6255"/>
        <source>Palette Editor</source>
        <translation>パレットエディター</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6256"/>
        <source>Constraints</source>
        <translation>制約</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6257"/>
        <source>Shade Ramps</source>
        <translation>カラーランプ</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6259"/>
        <source>Analytics</source>
        <translation>分析</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6260"/>
        <source>Tileset Editor</source>
        <translation>タイルセットエディター</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6261"/>
        <source>Tilemap Layers</source>
        <translation>タイルマップレイヤー</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6262"/>
        <source>Tilemap Canvas</source>
        <translation>タイルマップキャンバス</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6263"/>
        <source>Batch Export</source>
        <translation>一括エクスポート</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6264"/>
        <source>Macros</source>
        <translation>マクロ</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6265"/>
        <source>Script Runner</source>
        <translation>スクリプトランナー</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6266"/>
        <source>Plugins</source>
        <translation>プラグイン</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6267"/>
        <source>Batch Recolour</source>
        <translation>一括色替え</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6268"/>
        <source>Procedural Generation</source>
        <translation>プロシージャル生成</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6269"/>
        <source>Shared Projects</source>
        <translation>共有プロジェクト</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6270"/>
        <source>Comments</source>
        <translation>コメント</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6271"/>
        <source>Presence</source>
        <translation>プレゼンス</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6272"/>
        <source>Branching</source>
        <translation>ブランチ</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6273"/>
        <source>Asset Library</source>
        <translation>アセットライブラリ</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6274"/>
        <source>Asset Search</source>
        <translation>アセット検索</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6275"/>
        <source>Asset Tagging</source>
        <translation>アセットのタグ付け</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6276"/>
        <source>Dependency Graph</source>
        <translation>依存関係グラフ</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6277"/>
        <source>Asset Versions</source>
        <translation>アセットのバージョン</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6278"/>
        <source>Asset Reuse</source>
        <translation>アセットの再利用</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6282"/>
        <source>Real-Size Preview</source>
        <translation>実寸プレビュー</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6283"/>
        <source>Timelapse</source>
        <translation>タイムラプス</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6284"/>
        <source>Reopened Recording</source>
        <translation>再度開いた記録</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6285"/>
        <source>Open documents</source>
        <translation>開いているドキュメント</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6286"/>
        <source>Floating selection status</source>
        <translation>フローティング選択範囲の状態</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6290"/>
        <source>Pencil</source>
        <translation>鉛筆</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6291"/>
        <source>Eraser</source>
        <translation>消しゴム</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6292"/>
        <source>Fill</source>
        <translation>バケツ</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6293"/>
        <source>Line</source>
        <translation>直線</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6294"/>
        <source>Colour picker</source>
        <translation>スポイト</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6295"/>
        <source>Rectangle</source>
        <translation>長方形</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6296"/>
        <source>Ellipse</source>
        <translation>楕円</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6297"/>
        <source>Rectangle select</source>
        <translation>矩形選択</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6298"/>
        <source>Lasso select</source>
        <translation>投げ縄選択</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6299"/>
        <source>Magic wand</source>
        <translation>自動選択</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6300"/>
        <location filename="../ui/main_window.py" line="6359"/>
        <source>Dither</source>
        <translation>ディザ</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6309"/>
        <source>&amp;New</source>
        <translation>新規作成</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6310"/>
        <source>&amp;Open…</source>
        <translation>開く…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6311"/>
        <source>&amp;Save</source>
        <translation>保存</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6312"/>
        <source>Save &amp;As…</source>
        <translation>名前を付けて保存…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6313"/>
        <source>&amp;Export…</source>
        <translation>エクスポート…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6314"/>
        <source>&amp;Close</source>
        <translation>閉じる</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6316"/>
        <source>&amp;Connect…</source>
        <translation>接続…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6317"/>
        <source>&amp;Disconnect</source>
        <translation>切断</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6318"/>
        <source>&amp;Save to Cloud…</source>
        <translation>クラウドに保存…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6319"/>
        <source>&amp;Open from Cloud…</source>
        <translation>クラウドから開く…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6320"/>
        <source>&amp;Version History…</source>
        <translation>バージョン履歴…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6322"/>
        <source>Start &amp;Real-time…</source>
        <translation>リアルタイムを開始…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6323"/>
        <source>Stop Real-&amp;time</source>
        <translation>リアルタイムを停止</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6324"/>
        <source>Show &amp;Live Cursors</source>
        <translation>ライブカーソルを表示</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6325"/>
        <source>Zoom &amp;In</source>
        <translation>ズームイン</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6326"/>
        <source>Zoom &amp;Out</source>
        <translation>ズームアウト</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6327"/>
        <source>&amp;Fit to View</source>
        <translation>ビューに合わせる</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6328"/>
        <source>Fit to &amp;Content</source>
        <translation>コンテンツに合わせる</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6329"/>
        <source>Show &amp;Grid</source>
        <translation>グリッドを表示</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6330"/>
        <source>&amp;Snap to Grid</source>
        <translation>グリッドにスナップ</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6331"/>
        <source>&amp;Anti-aliasing Off</source>
        <translation>アンチエイリアスをオフ</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6332"/>
        <source>&amp;Tiled Mode</source>
        <translation>タイルモード</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6333"/>
        <source>Light</source>
        <translation>ライト</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6334"/>
        <source>Dark</source>
        <translation>ダーク</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6337"/>
        <source>New Tileset from Image…</source>
        <translation>画像から新しいタイルセット…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6338"/>
        <source>New Tilemap</source>
        <translation>新しいタイルマップ</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6339"/>
        <source>Import Tiled JSON…</source>
        <translation>Tiled JSON をインポート…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6340"/>
        <source>Export Tiled JSON…</source>
        <translation>Tiled JSON をエクスポート…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6341"/>
        <source>Stamp Tool</source>
        <translation>スタンプツール</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6342"/>
        <source>Place the selected tile</source>
        <translation>選択したタイルを配置</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6343"/>
        <source>Tile Eraser</source>
        <translation>タイル消しゴム</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6344"/>
        <source>Clear the target cell</source>
        <translation>対象のセルを消去</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6345"/>
        <source>Rectangle Fill</source>
        <translation>矩形塗りつぶし</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6347"/>
        <source>Fill a dragged rectangle with the selected tile</source>
        <translation>ドラッグした矩形を選択したタイルで塗りつぶす</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6349"/>
        <source>Flip Stamp Horizontal</source>
        <translation>スタンプを左右反転</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6350"/>
        <source>Flip Stamp Vertical</source>
        <translation>スタンプを上下反転</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6351"/>
        <source>Rotate Stamp 90° CW</source>
        <translation>スタンプを 90° 時計回りに回転</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6355"/>
        <source>Fille&amp;d Shapes</source>
        <translation>塗りつぶし図形</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6356"/>
        <source>&amp;Pixel Perfect</source>
        <translation>ピクセルパーフェクト</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6357"/>
        <source>Tolerance</source>
        <translation>許容値</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6358"/>
        <source>Magic-wand tolerance</source>
        <translation>自動選択の許容値</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6360"/>
        <source>Dither mode</source>
        <translation>ディザモード</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6361"/>
        <source>Ordered (Bayer)</source>
        <translation>組織的ディザ (Bayer)</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6362"/>
        <source>Floyd–Steinberg</source>
        <translation>Floyd–Steinberg</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6363"/>
        <source>&amp;Extract from Image…</source>
        <translation>画像から抽出…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6364"/>
        <source>Palette &amp;Swap…</source>
        <translation>パレットスワップ…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6366"/>
        <source>Convert to Inde&amp;xed</source>
        <translation>インデックスカラーに変換</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6367"/>
        <source>&amp;Convert to RGBA</source>
        <translation>RGBA に変換</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6369"/>
        <source>Select &amp;All</source>
        <translation>すべて選択</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6370"/>
        <source>&amp;Deselect</source>
        <translation>選択を解除</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6371"/>
        <source>&amp;Invert Selection</source>
        <translation>選択範囲を反転</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6372"/>
        <source>&amp;Clear Selection</source>
        <translation>選択範囲を消去</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6374"/>
        <source>Flip &amp;Horizontal</source>
        <translation>左右反転</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6375"/>
        <source>Flip &amp;Vertical</source>
        <translation>上下反転</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6376"/>
        <source>Rotate 90° C&amp;W</source>
        <translation>90° 時計回りに回転</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6377"/>
        <source>Rotate 90° &amp;CCW</source>
        <translation>90° 反時計回りに回転</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6378"/>
        <source>&amp;Scale…</source>
        <translation>拡大縮小…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6379"/>
        <source>Canvas S&amp;ize…</source>
        <translation>キャンバスサイズ…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6380"/>
        <source>&amp;Rotate (RotSprite)…</source>
        <translation>回転 (RotSprite)…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6382"/>
        <source>Guides &amp;&amp; &amp;Rulers</source>
        <translation>ガイド &amp;&amp; 定規</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6383"/>
        <source>&amp;Isometric Grid</source>
        <translation>アイソメトリックグリッド</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6384"/>
        <source>&amp;Configure Isometric Grid…</source>
        <translation>アイソメトリックグリッドを設定…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6385"/>
        <source>&amp;Perspective Grid</source>
        <translation>パースグリッド</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6386"/>
        <source>Confi&amp;gure Perspective…</source>
        <translation>パースグリッドを設定…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6387"/>
        <source>&amp;New View</source>
        <translation>新しいビュー</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6388"/>
        <source>Reference &amp;Board</source>
        <translation>リファレンスボード</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6390"/>
        <source>&amp;File</source>
        <translation>ファイル</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6391"/>
        <source>&amp;Edit</source>
        <translation>編集</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6392"/>
        <source>&amp;Select</source>
        <translation>選択</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6393"/>
        <source>&amp;Image</source>
        <translation>画像</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6394"/>
        <source>&amp;View</source>
        <translation>表示</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6395"/>
        <source>Visual Ai&amp;ds</source>
        <translation>表示補助</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6396"/>
        <source>&amp;Palette</source>
        <translation>パレット</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6397"/>
        <source>Tile&amp;map</source>
        <translation>タイルマップ</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6398"/>
        <source>&amp;Automation</source>
        <translation>自動化</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6399"/>
        <source>&amp;Cloud</source>
        <translation>クラウド</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6400"/>
        <source>&amp;Library</source>
        <translation>ライブラリ</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6402"/>
        <source>&amp;Register Active Document…</source>
        <translation>アクティブなドキュメントを登録…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6404"/>
        <source>Register &amp;Selection…</source>
        <translation>選択範囲を登録…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6405"/>
        <source>&amp;Import Asset…</source>
        <translation>アセットをインポート…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6406"/>
        <source>&amp;Export Asset…</source>
        <translation>アセットをエクスポート…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6407"/>
        <source>Export Project &amp;Bundle…</source>
        <translation>プロジェクトバンドルをエクスポート…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6408"/>
        <source>I&amp;mport Project Bundle…</source>
        <translation>プロジェクトバンドルをインポート…</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6409"/>
        <source>&amp;Theme</source>
        <translation>テーマ</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6410"/>
        <source>La&amp;nguage</source>
        <translation>言語</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6411"/>
        <source>&amp;Help</source>
        <translation>ヘルプ</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6412"/>
        <source>&amp;User Guide</source>
        <translation>ユーザーガイド</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6413"/>
        <source>&amp;About PixelArt Creator</source>
        <translation>PixelArt Creator について</translation>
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
        <translation>スタイル</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6427"/>
        <source>Choose the visual style</source>
        <translation>ビジュアルスタイルを選択</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6430"/>
        <source>Use system &amp;font</source>
        <translation>システムフォントを使用</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6432"/>
        <source>Use the operating system&apos;s interface font instead of Nifen Art</source>
        <translation>Nifen Art の代わりに、オペレーティングシステムのインターフェイスフォントを使用します</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6435"/>
        <source>Pixel-perfect &amp;interface</source>
        <translation>ピクセルパーフェクトインターフェイス</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="6438"/>
        <source>Scale the interface by whole numbers only (next launch)</source>
        <translation>インターフェイスを整数倍でのみ拡大縮小します (次回起動時)</translation>
    </message>
</context>
<context>
    <name>New_Document_Dialog</name>
    <message>
        <location filename="../ui/new_document_dialog.py" line="81"/>
        <source>New Document</source>
        <translation>新しいドキュメント</translation>
    </message>
    <message>
        <location filename="../ui/new_document_dialog.py" line="82"/>
        <source>New document dialog</source>
        <translation>新しいドキュメントのダイアログ</translation>
    </message>
    <message>
        <location filename="../ui/new_document_dialog.py" line="83"/>
        <source>Document width in pixels</source>
        <translation>ドキュメントの幅 (ピクセル)</translation>
    </message>
    <message>
        <location filename="../ui/new_document_dialog.py" line="84"/>
        <source>Document height in pixels</source>
        <translation>ドキュメントの高さ (ピクセル)</translation>
    </message>
    <message>
        <location filename="../ui/new_document_dialog.py" line="85"/>
        <source>Width (px)</source>
        <translation>幅 (px)</translation>
    </message>
    <message>
        <location filename="../ui/new_document_dialog.py" line="86"/>
        <source>Height (px)</source>
        <translation>高さ (px)</translation>
    </message>
</context>
<context>
    <name>Onion_Skin_Controls</name>
    <message>
        <location filename="../ui/onion_skin_controls.py" line="108"/>
        <location filename="../ui/onion_skin_controls.py" line="176"/>
        <source>Previous frames</source>
        <extracomment>Emitted with the current :class:`OnionSettings` on any change (live update).</extracomment>
        <translation>前のフレーム</translation>
    </message>
    <message>
        <location filename="../ui/onion_skin_controls.py" line="109"/>
        <location filename="../ui/onion_skin_controls.py" line="177"/>
        <source>Next frames</source>
        <translation>次のフレーム</translation>
    </message>
    <message>
        <location filename="../ui/onion_skin_controls.py" line="135"/>
        <location filename="../ui/onion_skin_controls.py" line="183"/>
        <source>Previous-frame tint</source>
        <translation>前のフレームの色合い</translation>
    </message>
    <message>
        <location filename="../ui/onion_skin_controls.py" line="142"/>
        <location filename="../ui/onion_skin_controls.py" line="185"/>
        <source>Next-frame tint</source>
        <translation>次のフレームの色合い</translation>
    </message>
    <message>
        <location filename="../ui/onion_skin_controls.py" line="173"/>
        <source>Onion skin controls</source>
        <translation>オニオンスキンコントロール</translation>
    </message>
    <message>
        <location filename="../ui/onion_skin_controls.py" line="174"/>
        <source>Enable onion skinning</source>
        <translation>オニオンスキンを有効にする</translation>
    </message>
    <message>
        <location filename="../ui/onion_skin_controls.py" line="175"/>
        <source>Onion skin toggle</source>
        <translation>オニオンスキンの切り替え</translation>
    </message>
    <message>
        <location filename="../ui/onion_skin_controls.py" line="178"/>
        <source>Previous onion frame count</source>
        <translation>前のオニオンフレーム数</translation>
    </message>
    <message>
        <location filename="../ui/onion_skin_controls.py" line="179"/>
        <source>How many earlier frames to ghost</source>
        <translation>残像として表示する前のフレームの数</translation>
    </message>
    <message>
        <location filename="../ui/onion_skin_controls.py" line="180"/>
        <source>Next onion frame count</source>
        <translation>次のオニオンフレーム数</translation>
    </message>
    <message>
        <location filename="../ui/onion_skin_controls.py" line="181"/>
        <source>How many later frames to ghost</source>
        <translation>残像として表示する後のフレームの数</translation>
    </message>
    <message>
        <location filename="../ui/onion_skin_controls.py" line="182"/>
        <location filename="../ui/onion_skin_controls.py" line="184"/>
        <source>Tint…</source>
        <translation>色合い…</translation>
    </message>
</context>
<context>
    <name>Overwrite_Confirm_Dialog</name>
    <message>
        <location filename="../ui/overwrite_confirm_dialog.py" line="76"/>
        <source>Overwrite Existing Pixels?</source>
        <translation>既存のピクセルを上書きしますか?</translation>
    </message>
    <message>
        <location filename="../ui/overwrite_confirm_dialog.py" line="77"/>
        <location filename="../ui/project_prefs_actions.py" line="223"/>
        <source>Overwrite existing pixels confirmation</source>
        <translation>既存ピクセルの上書き確認</translation>
    </message>
    <message>
        <location filename="../ui/overwrite_confirm_dialog.py" line="80"/>
        <source>The destination already has pixels on it. Continuing replaces that content. This can be undone.</source>
        <translation>対象にはすでにピクセルがあります。続行すると、その内容が置き換えられます。この操作は元に戻せます。</translation>
    </message>
    <message>
        <location filename="../ui/overwrite_confirm_dialog.py" line="84"/>
        <source>Overwrite warning</source>
        <translation>上書きの警告</translation>
    </message>
    <message>
        <location filename="../ui/overwrite_confirm_dialog.py" line="85"/>
        <source>Don&apos;t ask again for this project</source>
        <translation>このプロジェクトでは今後確認しない</translation>
    </message>
    <message>
        <location filename="../ui/overwrite_confirm_dialog.py" line="87"/>
        <source>Suppress this confirmation for the current project</source>
        <translation>現在のプロジェクトでこの確認を表示しない</translation>
    </message>
    <message>
        <location filename="../ui/overwrite_confirm_dialog.py" line="91"/>
        <location filename="../ui/overwrite_confirm_dialog.py" line="92"/>
        <source>Continue</source>
        <translation>続行</translation>
    </message>
    <message>
        <location filename="../ui/overwrite_confirm_dialog.py" line="95"/>
        <location filename="../ui/overwrite_confirm_dialog.py" line="96"/>
        <source>Cancel</source>
        <translation>キャンセル</translation>
    </message>
</context>
<context>
    <name>Palette_Analytics_View</name>
    <message>
        <location filename="../ui/palette_analytics_view.py" line="171"/>
        <source>Palette Analytics</source>
        <extracomment>Edge of a colour-swatch icon in the table, px (presentation-only sizing). Debounce window (ms) coalescing a burst of deferred refresh requests into a single buffer scan (presentation-only timing, not a domain tuning value — cf. _SWATCH_PX). Short enough to feel instant when the dock becomes visible.</extracomment>
        <translation>パレット分析</translation>
    </message>
    <message>
        <location filename="../ui/palette_analytics_view.py" line="172"/>
        <source>Palette analytics view</source>
        <translation>パレット分析ビュー</translation>
    </message>
    <message>
        <location filename="../ui/palette_analytics_view.py" line="173"/>
        <source>Colour usage counts</source>
        <translation>色の使用回数</translation>
    </message>
    <message>
        <location filename="../ui/palette_analytics_view.py" line="175"/>
        <source>Colour / Index</source>
        <translation>色 / インデックス</translation>
    </message>
    <message>
        <location filename="../ui/palette_analytics_view.py" line="175"/>
        <source>Usage count</source>
        <translation>使用回数</translation>
    </message>
    <message>
        <location filename="../ui/palette_analytics_view.py" line="177"/>
        <source>Refresh</source>
        <translation>更新</translation>
    </message>
</context>
<context>
    <name>Palette_Constraint_Panel</name>
    <message>
        <location filename="../ui/palette_constraint_panel.py" line="60"/>
        <source>Constrain to Hardware Palette</source>
        <extracomment>Preset identifiers routed back to the shell (which owns the logic call). Emitted with a preset id (``PRESET_NES`` / ``PRESET_GAME_BOY``) on click.</extracomment>
        <translation>ハードウェアパレットに制限</translation>
    </message>
    <message>
        <location filename="../ui/palette_constraint_panel.py" line="61"/>
        <source>Palette constraint presets</source>
        <translation>パレット制限のプリセット</translation>
    </message>
    <message>
        <location filename="../ui/palette_constraint_panel.py" line="62"/>
        <source>Constrain to NES</source>
        <translation>NES に制限</translation>
    </message>
    <message>
        <location filename="../ui/palette_constraint_panel.py" line="63"/>
        <source>Constrain to Game Boy</source>
        <translation>Game Boy に制限</translation>
    </message>
</context>
<context>
    <name>Palette_Editor_Panel</name>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="226"/>
        <location filename="../ui/palette_editor_panel.py" line="230"/>
        <source>Add Colour</source>
        <extracomment>Edge of an editor swatch icon, px (presentation-only sizing). Maps a save/open dialog filter label to the ``palette_io`` format token. Emitted with an RGBA tuple when a swatch is selected (sets active colour).</extracomment>
        <translation>色を追加</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="226"/>
        <source>The palette is full.</source>
        <translation>パレットがいっぱいです。</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="245"/>
        <source>Remove Colour</source>
        <translation>色を削除</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="257"/>
        <location filename="../ui/palette_editor_panel.py" line="271"/>
        <source>Reorder Palette</source>
        <translation>パレットを並べ替え</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="280"/>
        <location filename="../ui/palette_editor_panel.py" line="291"/>
        <source>Export Palette</source>
        <translation>パレットをエクスポート</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="302"/>
        <location filename="../ui/palette_editor_panel.py" line="314"/>
        <location filename="../ui/palette_editor_panel.py" line="320"/>
        <source>Import Palette</source>
        <translation>パレットをインポート</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="334"/>
        <source>Palette Editor</source>
        <translation>パレットエディター</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="335"/>
        <source>Palette editor panel</source>
        <translation>パレットエディターパネル</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="336"/>
        <source>Editable colour palette</source>
        <translation>編集可能なカラーパレット</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="337"/>
        <source>Add</source>
        <translation>追加</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="338"/>
        <source>Add the active colour</source>
        <translation>現在の色を追加</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="339"/>
        <source>Remove</source>
        <translation>削除</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="340"/>
        <source>Move Up</source>
        <translation>上へ移動</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="341"/>
        <source>Move Down</source>
        <translation>下へ移動</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="342"/>
        <source>Import…</source>
        <translation>インポート…</translation>
    </message>
    <message>
        <location filename="../ui/palette_editor_panel.py" line="343"/>
        <source>Export…</source>
        <translation>エクスポート…</translation>
    </message>
</context>
<context>
    <name>Palette_Panel</name>
    <message>
        <location filename="../ui/main_window.py" line="685"/>
        <source>Colour palette</source>
        <extracomment>Stable cloud recovery-slot key for the working document when no named cloud project is active (presentation-only identifier, not a domain tuning value). A sensible starter palette for a new document (usability, not a spec value). Swatch icon edge, px (presentation-only sizing, not a domain tuning value). Filename of the app-level Favourites store under AppConfigLocation (ADR-0004). Longest edge of a RotSprite preview thumbnail, px (presentation-only sizing, not a domain tuning value — cf. _SWATCH_PX). Tool ids whose stroke WRITES the active colour to the buffer: the value written is ``ctx.paint_value()`` / ``ctx.active_color`` itself, not merely a live-preview tint. These five run under REQ-P3-UI-006 leg (2) from a completed colour-hub pick; the other six tool ids (eraser, the three selection tools, picker, dither) hide the hub&apos;s wheel/value/numeric/harmony pick surface (``set_pick_surface_visible``) and never run from a hub pick, even a Favourites activation (SC-U006-13). Tool identifiers, not numeric tuning values, so this stays a set of the tools&apos; own ``tool_id`` class attributes rather than a `constants.py` entry. FIX 3 (2026-08-24 field defect, RC-1 follow-up). Every right-hand &quot;workflow&quot; panel is tabified into ONE dock group (``_add_workflow_dock``), and a Qt tab group&apos;s minimum width is the MAXIMUM over its members&apos; own content-derived ``minimumSizeHint()`` — verified up to 766 px for one panel (probe-runtime-canvas-20260824.py). That floor overrides FIX 1&apos;s ``CANVAS_PANE_WIDTH_RATIO`` split regardless of window width, so no per-panel edit can fix it: the override has to happen once, here, at the single place every workflow dock is created. Overriding ``QWidget.setMinimumWidth()`` on the panel (verified empirically to lower ``QDockWidget.minimumSizeHint()`` even though the panel&apos;s own ``minimumSizeHint()`` is unchanged and content can clip below it — Qt&apos;s dock layout consults the explicit minimum, not the generic ``QLayoutItem.minimumSize()`` ``expandedTo`` rule) is presentation sizing, not a domain tuning value, so it stays local exactly like _SWATCH_PX / _PREVIEW_MAX_EDGE_PX above — see the FIX-3 report note requesting this be promoted to logic/constants.py (a logic-layer surface) as e.g. ``WORKFLOW_DOCK_MIN_WIDTH_PX`` rather than reached into from here. Object names Qt gives a dock&apos;s two title-bar buttons. Qt builds their accessible names and descriptions from its own catalogue and does not keep them current across a language switch, so ``Main_Window`` reads the active texts from a fresh dock and sets them on every dock it holds. FIX 3 (2026-08-24 field defect). Bound on ``Main_Window._settle_width()``&apos;s event-flush loop (presentation-only startup timing, not a domain tuning value — cf. _SWATCH_PX / _PREVIEW_MAX_EDGE_PX above). Observed settling in 2 passes on the probe&apos;s offscreen run; this leaves generous headroom without risking an unbounded/hanging wait on a layout that never settles. FIX 1 (2026-08-24 field defect, RC-1 follow-up on the earlier FIX 1). The window was never given an explicit default size; Qt sized it to its layout hint, which on a real desktop happened to land the canvas at only ~10% of the window even after the FIX 1/FIX 3 dock-splitting work above, because that split is a RATIO of whatever width the window already has -- a window with no deliberate width defeats a width RATIO. Fraction of the primary screen&apos;s *available* geometry (excludes taskbars/docks) the window claims on first launch, absent any saved geometry restore (presentation-only startup sizing, not a domain tuning value -- cf. _WORKFLOW_DOCK_MIN_WIDTH_PX / _SWATCH_PX above). Report note: a candidate for promotion to logic/constants.py as e.g. DEFAULT_LAUNCH_SIZE_RATIO, exactly like that floor&apos;s own promotion note -- left local here on the same precedent.</extracomment>
        <translation>カラーパレット</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="686"/>
        <source>Palette panel</source>
        <translation>パレットパネル</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="687"/>
        <source>Colour mode</source>
        <translation>カラーモード</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="692"/>
        <source>Mode: Indexed</source>
        <translation>モード: インデックスカラー</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="694"/>
        <source>Mode: RGBA</source>
        <translation>モード: RGBA</translation>
    </message>
    <message>
        <location filename="../ui/main_window.py" line="696"/>
        <source>Mode: —</source>
        <translation>モード: —</translation>
    </message>
</context>
<context>
    <name>Palette_Swap_Dialog</name>
    <message>
        <location filename="../ui/palette_swap_dialog.py" line="106"/>
        <source>Palette Swap</source>
        <translation>パレットスワップ</translation>
    </message>
    <message>
        <location filename="../ui/palette_swap_dialog.py" line="107"/>
        <source>Palette swap dialog</source>
        <translation>パレットスワップのダイアログ</translation>
    </message>
    <message>
        <location filename="../ui/palette_swap_dialog.py" line="108"/>
        <source>From index</source>
        <translation>変更前のインデックス</translation>
    </message>
    <message>
        <location filename="../ui/palette_swap_dialog.py" line="109"/>
        <source>To index</source>
        <translation>変更後のインデックス</translation>
    </message>
    <message>
        <location filename="../ui/palette_swap_dialog.py" line="110"/>
        <source>Source index</source>
        <translation>元のインデックス</translation>
    </message>
    <message>
        <location filename="../ui/palette_swap_dialog.py" line="111"/>
        <source>Target index</source>
        <translation>先のインデックス</translation>
    </message>
    <message>
        <location filename="../ui/palette_swap_dialog.py" line="112"/>
        <source>Add</source>
        <translation>追加</translation>
    </message>
    <message>
        <location filename="../ui/palette_swap_dialog.py" line="113"/>
        <source>Remove</source>
        <translation>削除</translation>
    </message>
    <message>
        <location filename="../ui/palette_swap_dialog.py" line="114"/>
        <source>Index remap entries</source>
        <translation>インデックス置き換えの項目</translation>
    </message>
</context>
<context>
    <name>Playback_Controls</name>
    <message>
        <location filename="../ui/playback_controls.py" line="364"/>
        <source>Loop</source>
        <extracomment>Type of the per-tick step yielded by the sequencing engine: (index, ms). Emitted with the frame index to display on each playback tick (scrub-like). Emitted ``True`` when playback becomes active, ``False`` when it halts. The shell suppresses onion skinning while active (CL-11).</extracomment>
        <translation>ループ</translation>
    </message>
    <message>
        <location filename="../ui/playback_controls.py" line="365"/>
        <source>Once</source>
        <translation>1 回</translation>
    </message>
    <message>
        <location filename="../ui/playback_controls.py" line="366"/>
        <source>Ping-Pong</source>
        <translation>往復</translation>
    </message>
    <message>
        <location filename="../ui/playback_controls.py" line="367"/>
        <source>Reverse</source>
        <translation>逆再生</translation>
    </message>
    <message>
        <location filename="../ui/playback_controls.py" line="372"/>
        <source>Playback controls</source>
        <translation>再生コントロール</translation>
    </message>
    <message>
        <location filename="../ui/playback_controls.py" line="373"/>
        <location filename="../ui/playback_controls.py" line="375"/>
        <source>Play</source>
        <translation>再生</translation>
    </message>
    <message>
        <location filename="../ui/playback_controls.py" line="374"/>
        <source>Play (Space)</source>
        <translation>再生 (Space)</translation>
    </message>
    <message>
        <location filename="../ui/playback_controls.py" line="376"/>
        <location filename="../ui/playback_controls.py" line="378"/>
        <source>Pause</source>
        <translation>一時停止</translation>
    </message>
    <message>
        <location filename="../ui/playback_controls.py" line="377"/>
        <source>Pause (Space)</source>
        <translation>一時停止 (Space)</translation>
    </message>
    <message>
        <location filename="../ui/playback_controls.py" line="379"/>
        <location filename="../ui/playback_controls.py" line="381"/>
        <source>Stop</source>
        <translation>停止</translation>
    </message>
    <message>
        <location filename="../ui/playback_controls.py" line="380"/>
        <source>Stop and return to the start frame</source>
        <translation>停止して開始フレームに戻る</translation>
    </message>
    <message>
        <location filename="../ui/playback_controls.py" line="382"/>
        <source>Playback mode</source>
        <translation>再生モード</translation>
    </message>
    <message>
        <location filename="../ui/playback_controls.py" line="383"/>
        <source>Global playback mode</source>
        <translation>全体の再生モード</translation>
    </message>
</context>
<context>
    <name>Plugin_Manager_Panel</name>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="138"/>
        <source>Add Plugin Manifest</source>
        <extracomment>Enabled plugin handles keyed by plugin name (view/session state).</extracomment>
        <translation>プラグインマニフェストを追加</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="140"/>
        <source>Manifest files (*.json)</source>
        <translation>マニフェストファイル (*.json)</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="149"/>
        <source>Install Failed</source>
        <translation>インストールに失敗しました</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="176"/>
        <source>No Manifest</source>
        <translation>マニフェストなし</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="178"/>
        <source>This plugin has no loaded manifest. Use Add Manifest to load its declared permissions before enabling it.</source>
        <translation>このプラグインにはマニフェストが読み込まれていません。有効にする前に、[マニフェストを追加] で宣言された権限を読み込んでください。</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="185"/>
        <source>Enable Plugin</source>
        <translation>プラグインを有効化</translation>
    </message>
    <message>
        <source>Enable %1 and grant it these permissions?

%2

The plugin runs sandboxed and can only edit through reversible commands. It cannot reach the UI, filesystem, or network.</source>
        <translation type="vanished">%1 を有効にして、次の権限を付与しますか?

%2

プラグインはサンドボックス内で実行され、元に戻せるコマンドを通じてのみ編集できます。UI、ファイルシステム、ネットワークにはアクセスできません。</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="187"/>
        <source>Enable %1 and approve these permissions?

%2

Plugins are not isolated from your computer. Only enable plugins you trust. These permissions are checked only on requests made through the app&apos;s permission object, not on what the plugin&apos;s own code can do.</source>
        <translation>%1 を有効にして、次の権限を許可しますか?

%2

プラグインはコンピューターから分離されていません。自分が信頼するプラグインだけを有効にしてください。これらの権限は、アプリの権限オブジェクトを通じて行われた要求に対してだけ検査され、プラグイン自身のコードにできることに対しては検査されません。</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="203"/>
        <source>Enable Failed</source>
        <translation>有効化に失敗しました</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="234"/>
        <source>enabled</source>
        <translation>有効</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="234"/>
        <source>disabled</source>
        <translation>無効</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="235"/>
        <source>%1 v%2 — %3</source>
        <translation>%1 v%2 — %3</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="264"/>
        <source>(no manifest loaded — permissions unknown)</source>
        <translation>(マニフェスト未読み込み — 権限不明)</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="278"/>
        <source>Read the open document</source>
        <translation>開いているドキュメントの読み取り</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="280"/>
        <source>Change the document through the app&apos;s commands</source>
        <translation>アプリのコマンドを通じたドキュメントの変更</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="282"/>
        <source>Add new script commands</source>
        <translation>新しいスクリプトコマンドの追加</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="284"/>
        <source>Add new procedural generation commands</source>
        <translation>新しいプロシージャル生成コマンドの追加</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="299"/>
        <source>Select a plugin to view its permissions.</source>
        <translation>プラグインを選択すると、その権限を表示します。</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="309"/>
        <source>Refresh</source>
        <translation>更新</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="310"/>
        <source>Add Manifest…</source>
        <translation>マニフェストを追加…</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="311"/>
        <source>Enable</source>
        <translation>有効にする</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="312"/>
        <source>Disable</source>
        <translation>無効にする</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="313"/>
        <source>Declared permissions:</source>
        <translation>宣言された権限:</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="314"/>
        <source>Plugin manager</source>
        <translation>プラグインマネージャー</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="315"/>
        <source>Discovered and installed plugins</source>
        <translation>検出済みおよびインストール済みのプラグイン</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="316"/>
        <source>Selected plugin permissions</source>
        <translation>選択したプラグインの権限</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="317"/>
        <source>Refresh the plugin list</source>
        <translation>プラグインの一覧を更新</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="318"/>
        <source>Add a plugin manifest</source>
        <translation>プラグインのマニフェストを追加</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="319"/>
        <source>Enable the selected plugin</source>
        <translation>選択したプラグインを有効にする</translation>
    </message>
    <message>
        <location filename="../ui/plugin_manager_panel.py" line="320"/>
        <source>Disable the selected plugin</source>
        <translation>選択したプラグインを無効にする</translation>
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
        <translation>プレゼンス</translation>
    </message>
    <message>
        <location filename="../ui/presence_panel.py" line="102"/>
        <source>Open a shared project first.</source>
        <translation>先に共有プロジェクトを開いてください。</translation>
    </message>
    <message>
        <location filename="../ui/presence_panel.py" line="110"/>
        <source>Enter your member id to announce presence.</source>
        <translation>メンバー ID を入力してプレゼンスを通知してください。</translation>
    </message>
    <message>
        <location filename="../ui/presence_panel.py" line="164"/>
        <source>Members currently present in the shared project. Presence is ephemeral and is never saved into the project file.</source>
        <translation>共有プロジェクトに現在参加しているメンバーです。プレゼンスは一時的な情報で、プロジェクトファイルには保存されません。</translation>
    </message>
    <message>
        <location filename="../ui/presence_panel.py" line="168"/>
        <location filename="../ui/presence_panel.py" line="169"/>
        <source>Your member id</source>
        <translation>あなたのメンバー ID</translation>
    </message>
    <message>
        <location filename="../ui/presence_panel.py" line="170"/>
        <source>Join</source>
        <translation>参加</translation>
    </message>
    <message>
        <location filename="../ui/presence_panel.py" line="171"/>
        <source>Announce your presence</source>
        <translation>プレゼンスを通知</translation>
    </message>
    <message>
        <location filename="../ui/presence_panel.py" line="172"/>
        <source>Leave</source>
        <translation>退出</translation>
    </message>
    <message>
        <location filename="../ui/presence_panel.py" line="173"/>
        <source>Clear your presence</source>
        <translation>プレゼンスを解除</translation>
    </message>
    <message>
        <location filename="../ui/presence_panel.py" line="174"/>
        <source>Present members</source>
        <translation>参加中のメンバー</translation>
    </message>
</context>
<context>
    <name>Prewarm_Indicator</name>
    <message>
        <location filename="../ui/prewarm_indicator.py" line="81"/>
        <source>Playback preparation progress</source>
        <extracomment>Emitted when the user cancels the pre-warm (wired to Stop by the shell).</extracomment>
        <translation>再生準備の進行状況</translation>
    </message>
    <message>
        <location filename="../ui/prewarm_indicator.py" line="82"/>
        <source>Preparing playback…</source>
        <translation>再生を準備中…</translation>
    </message>
    <message>
        <location filename="../ui/prewarm_indicator.py" line="83"/>
        <source>Frames prepared</source>
        <translation>準備済みフレーム</translation>
    </message>
    <message>
        <location filename="../ui/prewarm_indicator.py" line="84"/>
        <source>Cancel</source>
        <translation>キャンセル</translation>
    </message>
    <message>
        <location filename="../ui/prewarm_indicator.py" line="85"/>
        <location filename="../ui/prewarm_indicator.py" line="86"/>
        <source>Cancel playback preparation</source>
        <translation>再生の準備をキャンセル</translation>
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
        <translation>実行中…</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="158"/>
        <source>Done</source>
        <translation>完了</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="159"/>
        <source>Idle</source>
        <translation>待機中</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="174"/>
        <source>Procedural Generation</source>
        <translation>プロシージャル生成</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="197"/>
        <source>Value noise</source>
        <translation>バリューノイズ</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="198"/>
        <source>Gradient noise</source>
        <translation>グラデーションノイズ</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="199"/>
        <source>OpenSimplex noise</source>
        <translation>OpenSimplex ノイズ</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="200"/>
        <source>Cellular automata</source>
        <translation>セルオートマトン</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="201"/>
        <source>Dithered gradient</source>
        <translation>ディザグラデーション</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="207"/>
        <source>Algorithm</source>
        <translation>アルゴリズム</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="208"/>
        <source>Seed</source>
        <translation>シード</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="209"/>
        <source>Width</source>
        <translation>幅</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="210"/>
        <source>Height</source>
        <translation>高さ</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="211"/>
        <source>Frequency</source>
        <translation>周波数</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="212"/>
        <source>Octaves</source>
        <translation>オクターブ</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="215"/>
        <source>Generate</source>
        <translation>生成</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="217"/>
        <source>Procedural generation</source>
        <translation>プロシージャル生成</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="218"/>
        <source>Generation algorithm</source>
        <translation>生成アルゴリズム</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="219"/>
        <source>Random seed</source>
        <translation>乱数シード</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="220"/>
        <source>Output width in pixels</source>
        <translation>出力の幅 (ピクセル)</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="221"/>
        <source>Output height in pixels</source>
        <translation>出力の高さ (ピクセル)</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="222"/>
        <source>Noise base frequency</source>
        <translation>ノイズの基本周波数</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="223"/>
        <source>Noise octaves</source>
        <translation>ノイズのオクターブ数</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="224"/>
        <source>Generate content</source>
        <translation>コンテンツを生成</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="225"/>
        <source>Progress</source>
        <translation>進行状況</translation>
    </message>
    <message>
        <location filename="../ui/procgen_panel.py" line="226"/>
        <source>Generation progress</source>
        <translation>生成の進行状況</translation>
    </message>
</context>
<context>
    <name>Provider_Config_Dialog</name>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="258"/>
        <source>The OS keyring is unavailable; install the &apos;assistant_live&apos; extra to store an API key. The provider settings were saved.</source>
        <extracomment>Provider-kind identifiers. These double as the keyring service namespace segment (``pixelart-creator:assistant:{provider}``) and the adapter&apos;s ``provider`` arg, so the key stored here is the key the adapter loads. Module-local vocabulary (ADR-0001), not a numeric constant. The keyring account the single-user key is stored under (matches ``data/llm``&apos;s ``_DEFAULT_ACCOUNT`` so the adapter loads the same credential). :class:`QSettings` group + keys for the NON-SECRET configuration only. Sensible default endpoints per provider kind (the user may override).</extracomment>
        <translation>OS のキーリングが利用できません。API キーを保存するには、“assistant_live” extra をインストールしてください。プロバイダーの設定は保存されました。</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="269"/>
        <source>Could not store the API key: {0}</source>
        <translation>API キーを保存できませんでした: {0}</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="282"/>
        <source>Configure AI Assistant Provider</source>
        <translation>AI アシスタントのプロバイダーを設定</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="283"/>
        <source>AI assistant provider configuration</source>
        <translation>AI アシスタントのプロバイダー設定</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="284"/>
        <source>OpenAI-compatible</source>
        <translation>OpenAI 互換</translation>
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
        <translation>プロバイダー</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="288"/>
        <source>Endpoint URL</source>
        <translation>エンドポイント URL</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="289"/>
        <source>Provider endpoint URL</source>
        <translation>プロバイダーのエンドポイント URL</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="290"/>
        <source>https://…</source>
        <translation>https://…</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="291"/>
        <source>Model</source>
        <translation>モデル</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="292"/>
        <source>Model name</source>
        <translation>モデル名</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="293"/>
        <source>e.g. gpt-4o-mini</source>
        <translation>例: gpt-4o-mini</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="294"/>
        <source>API key</source>
        <translation>API キー</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="295"/>
        <source>API key (stored in the OS keyring)</source>
        <translation>API キー (OS のキーリングに保存)</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="297"/>
        <source>Leave blank to keep the existing key</source>
        <translation>既存のキーを維持するには空欄のままにします</translation>
    </message>
    <message>
        <location filename="../ui/provider_config_dialog.py" line="301"/>
        <source>The API key is stored only in your OS keyring — never in a project file or a log.</source>
        <translation>API キーは OS のキーリングにのみ保存され、プロジェクトファイルやログには保存されません。</translation>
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
        <translation>実寸のキャリブレーション</translation>
    </message>
    <message>
        <location filename="../ui/real_size_preview_window.py" line="115"/>
        <source>Hold a ruler against the bar below and enter its measured length so real size matches your screen.</source>
        <translation>下のバーに定規を当てて測った長さを入力すると、実寸が画面に合うように調整されます。</translation>
    </message>
    <message>
        <location filename="../ui/real_size_preview_window.py" line="119"/>
        <source>Measured length</source>
        <translation>測定した長さ</translation>
    </message>
    <message>
        <location filename="../ui/real_size_preview_window.py" line="121"/>
        <source>Measured calibration bar length in millimetres</source>
        <translation>測定したキャリブレーションバーの長さ (ミリメートル)</translation>
    </message>
    <message>
        <location filename="../ui/real_size_preview_window.py" line="123"/>
        <source>Calibration bar</source>
        <translation>キャリブレーションバー</translation>
    </message>
</context>
<context>
    <name>Real_Size_Preview_Window</name>
    <message>
        <location filename="../ui/real_size_preview_window.py" line="258"/>
        <source>calibrated</source>
        <extracomment>A user-calibrated DPI override (``None`` =&gt; use the queried physical DPI).</extracomment>
        <translation>キャリブレーション済み</translation>
    </message>
    <message>
        <location filename="../ui/real_size_preview_window.py" line="258"/>
        <source>screen</source>
        <translation>画面</translation>
    </message>
    <message>
        <location filename="../ui/real_size_preview_window.py" line="261"/>
        <source>Real size: {0:.0f} PPI ({1}), scale {2:.2f}×</source>
        <translation>実寸: {0:.0f} PPI ({1})、倍率 {2:.2f}×</translation>
    </message>
    <message>
        <location filename="../ui/real_size_preview_window.py" line="269"/>
        <source>Real-Size Preview</source>
        <translation>実寸プレビュー</translation>
    </message>
    <message>
        <location filename="../ui/real_size_preview_window.py" line="270"/>
        <source>Real-size preview</source>
        <translation>実寸プレビュー</translation>
    </message>
    <message>
        <location filename="../ui/real_size_preview_window.py" line="271"/>
        <source>Real-size document preview</source>
        <translation>ドキュメントの実寸プレビュー</translation>
    </message>
    <message>
        <location filename="../ui/real_size_preview_window.py" line="272"/>
        <source>Calibrate…</source>
        <translation>キャリブレーション…</translation>
    </message>
</context>
<context>
    <name>Realtime_Client</name>
    <message>
        <location filename="../ui/realtime_worker.py" line="255"/>
        <source>no real-time transport configured</source>
        <extracomment>Builds a fresh :class:`TransportPort` on connect, called **on the worker thread**. Injectable so a test (or the out-of-CI WebSocket path) swaps the loopback transport with no UI change — the port is the provider-agnostic seam (REQ-P10-DATA-007). Poll cadence, seconds — how often the worker drains inbound frames when idle. A presentation-loop timing (not a domain tuning value, so module-local): outbound sends wake the loop immediately via the queue, so this only bounds inbound latency. Bounded wait for the worker thread to join on teardown, ms (presentation-only timing, mirrors ``cloud_worker._CLOUD_SHUTDOWN_WAIT_MS``). Past this the daemon backstop guarantees the thread cannot block interpreter exit. Sentinel pushed to the outbound queue to wake a blocking ``get`` on stop. ``(document_id, raw_frame_bytes)`` — one inbound, transport-validated framed message; the consumer routes it with ``sync_protocol.decode_message``. ``(connected,)`` — the worker joined (``True``) the document&apos;s relay. ``(kind,)`` — the worker hit a transport error (surfaced, never a crash); the payload is a ``FailureKind`` value, translated on the GUI thread. emitted once when the worker loop has fully exited (thread is ending). ``(document_id, raw_frame_bytes)`` — one inbound framed message (GUI thread). ``(connected,)`` — the real-time connection state changed. ``(message, is_failure)`` — a transport error occurred (surfaced to the user). ``is_failure`` is ``True`` for a failure sentence and ``False`` for a reason that is not one (no transport configured); the status bar frames the two differently.</extracomment>
        <translation>リアルタイムの通信手段が設定されていません</translation>
    </message>
</context>
<context>
    <name>Recovery_Prompt</name>
    <message>
        <location filename="../ui/recovery_prompt.py" line="74"/>
        <source>Recover Unsaved Work</source>
        <translation>未保存の作業を復旧</translation>
    </message>
    <message>
        <location filename="../ui/recovery_prompt.py" line="77"/>
        <source>Unsaved work from a previous session was found. Recover it into a new tab? Your last explicit save is not affected.</source>
        <translation>前回のセッションの未保存の作業が見つかりました。新しいタブに復旧しますか? 最後に明示的に保存した内容には影響しません。</translation>
    </message>
    <message>
        <location filename="../ui/recovery_prompt.py" line="81"/>
        <source>Recover</source>
        <translation>復旧</translation>
    </message>
    <message>
        <location filename="../ui/recovery_prompt.py" line="82"/>
        <source>Discard</source>
        <translation>破棄</translation>
    </message>
    <message>
        <location filename="../ui/recovery_prompt.py" line="83"/>
        <source>Recover unsaved work</source>
        <translation>未保存の作業を復旧</translation>
    </message>
    <message>
        <location filename="../ui/recovery_prompt.py" line="84"/>
        <source>Discard unsaved work</source>
        <translation>未保存の作業を破棄</translation>
    </message>
</context>
<context>
    <name>Reference_Board</name>
    <message>
        <source>Reference board full</source>
        <extracomment>Emitted with the picked RGBA tuple when a plain wheel notch travels the shared Favourites cursor (REQ-IS-UI-008, D-16). The board never touches the document/buffers/undo stack (REQ-P9-UI-010); this only sets the app-wide active colour/palette state, same as every other surface. The persisted Favourites model bound via :meth:`set_favourites_model` (D-16); ``None`` until the shell binds one.</extracomment>
        <translation type="vanished">リファレンスボードがいっぱいです</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/reference_board.py" line="322"/>
        <source>The board already holds the maximum of %n images.</source>
        <translation>
            <numerusform>ボードにはすでに上限の %n 枚の画像が配置されています。</numerusform>
        </translation>
    </message>
    <message>
        <source>Cannot load image</source>
        <translation type="vanished">画像を読み込めません</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="333"/>
        <source>The file could not be read as an image: {0}</source>
        <translation>ファイルを画像として読み取れませんでした: {0}</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="404"/>
        <source>Save Reference Board</source>
        <translation>リファレンスボードを保存</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="406"/>
        <location filename="../ui/reference_board.py" line="426"/>
        <source>Reference board (*.pixboard)</source>
        <translation>リファレンスボード (*.pixboard)</translation>
    </message>
    <message>
        <source>Save failed</source>
        <translation type="vanished">保存に失敗しました</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="424"/>
        <source>Open Reference Board</source>
        <translation>リファレンスボードを開く</translation>
    </message>
    <message>
        <source>Open failed</source>
        <translation type="vanished">開くことに失敗しました</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="320"/>
        <source>Reference Board Full</source>
        <extracomment>Emitted with the picked RGBA tuple when a plain wheel notch travels the shared Favourites cursor (REQ-IS-UI-008, D-16). The board never touches the document/buffers/undo stack (REQ-P9-UI-010); this only sets the app-wide active colour/palette state, same as every other surface. The persisted Favourites model bound via :meth:`set_favourites_model` (D-16); ``None`` until the shell binds one.</extracomment>
        <translation>リファレンスボードがいっぱいです</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="332"/>
        <source>Cannot Load Image</source>
        <translation>画像を読み込めません</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="415"/>
        <source>Save Failed</source>
        <translation>保存に失敗しました</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="436"/>
        <source>Open Failed</source>
        <translation>開くことに失敗しました</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="447"/>
        <source>Add Reference Image</source>
        <translation>リファレンス画像を追加</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="449"/>
        <source>Images (*.png *.jpg *.jpeg *.bmp *.gif)</source>
        <translation>画像 (*.png *.jpg *.jpeg *.bmp *.gif)</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="515"/>
        <source>Reference Board</source>
        <translation>リファレンスボード</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="516"/>
        <source>Reference board</source>
        <translation>リファレンスボード</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="517"/>
        <source>Reference board canvas</source>
        <translation>リファレンスボードのキャンバス</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="518"/>
        <source>Add Image…</source>
        <translation>画像を追加…</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="519"/>
        <source>Save…</source>
        <translation>保存…</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="520"/>
        <source>Open…</source>
        <translation>開く…</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="521"/>
        <source>Always on Top</source>
        <translation>常に手前に表示</translation>
    </message>
</context>
<context>
    <name>Reference_Item</name>
    <message>
        <location filename="../ui/reference_board.py" line="247"/>
        <source>Raise</source>
        <extracomment>Per-wheel-notch board zoom step. Corner grab-handle edge, in item-local px (REQ-P9-UI-006 resize gesture). No matching UI-metric constant exists in ``logic/constants.py`` today (gap reported in this task&apos;s EXIT_STATUS); this module already keeps its own UI-only metrics locally (see ``_BOARD_ZOOM_STEP`` above), so the same convention is followed here rather than inlining a literal (S12). Minimum absolute scale factor a corner-drag resize may reach (guards against a degenerate/zero-size or inverted reference item). Opposite-corner anchor used while resizing (the anchor stays fixed).</extracomment>
        <translation>前面へ移動</translation>
    </message>
    <message>
        <location filename="../ui/reference_board.py" line="250"/>
        <source>Lower</source>
        <translation>背面へ移動</translation>
    </message>
</context>
<context>
    <name>RotSprite_Dialog</name>
    <message>
        <location filename="../ui/rotsprite_dialog.py" line="93"/>
        <source>No preview</source>
        <extracomment>Angle input bounds, degrees (a full turn either way; not a domain tuning value). Preview label edge, px (presentation-only sizing). Renders a preview :class:`QImage` for a candidate angle (or ``None``).</extracomment>
        <translation>プレビューなし</translation>
    </message>
    <message>
        <location filename="../ui/rotsprite_dialog.py" line="106"/>
        <source>Rotate (RotSprite)</source>
        <translation>回転 (RotSprite)</translation>
    </message>
    <message>
        <location filename="../ui/rotsprite_dialog.py" line="107"/>
        <source>RotSprite rotation dialog</source>
        <translation>RotSprite 回転ダイアログ</translation>
    </message>
    <message>
        <location filename="../ui/rotsprite_dialog.py" line="108"/>
        <source>Rotation angle in degrees</source>
        <translation>回転角度 (度)</translation>
    </message>
    <message>
        <location filename="../ui/rotsprite_dialog.py" line="109"/>
        <source>Rotation preview</source>
        <translation>回転のプレビュー</translation>
    </message>
    <message>
        <location filename="../ui/rotsprite_dialog.py" line="110"/>
        <source>Angle (deg)</source>
        <translation>角度 (度)</translation>
    </message>
</context>
<context>
    <name>Ruler_Strip</name>
    <message>
        <location filename="../ui/guides_rulers_overlay.py" line="347"/>
        <source>Horizontal ruler</source>
        <extracomment>z-order in the aid band, just below the grid overlays so guides read under grids. Ruler strip thickness in device-independent px (presentation sizing). Default overlay/ruler colours (overridden by the theme&apos;s role colours, 025). Emitted ``(orientation, doc_position)`` when a guide is dragged out.</extracomment>
        <translation>水平方向の定規</translation>
    </message>
    <message>
        <location filename="../ui/guides_rulers_overlay.py" line="349"/>
        <source>Drag down to create a horizontal guide</source>
        <translation>下にドラッグして水平ガイドを作成</translation>
    </message>
    <message>
        <location filename="../ui/guides_rulers_overlay.py" line="352"/>
        <source>Vertical ruler</source>
        <translation>垂直方向の定規</translation>
    </message>
    <message>
        <location filename="../ui/guides_rulers_overlay.py" line="354"/>
        <source>Drag right to create a vertical guide</source>
        <translation>右にドラッグして垂直ガイドを作成</translation>
    </message>
</context>
<context>
    <name>Scale_Dialog</name>
    <message>
        <location filename="../ui/transform_dialog.py" line="111"/>
        <source>Scale Canvas</source>
        <translation>キャンバスを拡大縮小</translation>
    </message>
    <message>
        <location filename="../ui/transform_dialog.py" line="112"/>
        <source>Scale canvas dialog</source>
        <translation>キャンバス拡大縮小ダイアログ</translation>
    </message>
    <message>
        <location filename="../ui/transform_dialog.py" line="113"/>
        <source>Scale factor</source>
        <translation>拡大縮小の倍率</translation>
    </message>
    <message>
        <location filename="../ui/transform_dialog.py" line="114"/>
        <source>Target width in pixels</source>
        <translation>変更後の幅 (ピクセル)</translation>
    </message>
    <message>
        <location filename="../ui/transform_dialog.py" line="115"/>
        <source>Target height in pixels</source>
        <translation>変更後の高さ (ピクセル)</translation>
    </message>
    <message>
        <location filename="../ui/transform_dialog.py" line="116"/>
        <source>Factor</source>
        <translation>倍率</translation>
    </message>
    <message>
        <location filename="../ui/transform_dialog.py" line="117"/>
        <source>Width (px)</source>
        <translation>幅 (px)</translation>
    </message>
    <message>
        <location filename="../ui/transform_dialog.py" line="118"/>
        <source>Height (px)</source>
        <translation>高さ (px)</translation>
    </message>
</context>
<context>
    <name>Script_Runner_Panel</name>
    <message>
        <location filename="../ui/script_runner_panel.py" line="114"/>
        <source>Running…</source>
        <extracomment>A compact, copy-pasteable example so the empty editor is self-documenting. ``(ops, label)`` — the host should dispatch these DSL ops on the worker as one undoable grouped command (REQ-P8-UI-004/-009).</extracomment>
        <translation>実行中…</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="116"/>
        <source>Done</source>
        <translation>完了</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="117"/>
        <source>Idle</source>
        <translation>待機中</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="134"/>
        <source>Invalid JSON: %1</source>
        <translation>JSON が無効です: %1</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="141"/>
        <source>A script must be a JSON array of steps.</source>
        <translation>スクリプトはステップの JSON 配列である必要があります。</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="146"/>
        <source>Each step needs a &apos;name&apos; and optional &apos;params&apos;/&apos;seed&apos;.</source>
        <translation>各ステップには “name” が必要で、“params” と “seed” は省略可能です。</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="152"/>
        <source>Step &apos;name&apos; must be a string.</source>
        <translation>ステップの “name” は文字列である必要があります。</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="154"/>
        <source>Step &apos;params&apos; must be an object.</source>
        <translation>ステップの “params” はオブジェクトである必要があります。</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="165"/>
        <source>Script Error</source>
        <translation>スクリプトエラー</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="169"/>
        <location filename="../ui/script_runner_panel.py" line="191"/>
        <source>Run Script</source>
        <translation>スクリプトを実行</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="190"/>
        <source>DSL script (JSON list of steps):</source>
        <translation>DSL スクリプト (ステップの JSON リスト):</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="192"/>
        <source>Script runner</source>
        <translation>スクリプトランナー</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="193"/>
        <source>Script source</source>
        <translation>スクリプトのソース</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="194"/>
        <source>Run the script</source>
        <translation>スクリプトを実行</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="195"/>
        <source>Progress</source>
        <translation>進行状況</translation>
    </message>
    <message>
        <location filename="../ui/script_runner_panel.py" line="196"/>
        <source>Script run progress</source>
        <translation>スクリプト実行の進行状況</translation>
    </message>
</context>
<context>
    <name>Shade_Ramp_Picker</name>
    <message>
        <location filename="../ui/shade_ramp_picker.py" line="150"/>
        <source>Shade Ramps</source>
        <extracomment>Edge of a ramp swatch button, px (presentation-only sizing). Emitted with an RGBA tuple when a ramp swatch is activated. Emitted with a list of RGBA colours when a whole ramp is added.</extracomment>
        <translation>カラーランプ</translation>
    </message>
    <message>
        <location filename="../ui/shade_ramp_picker.py" line="151"/>
        <source>Shade ramp picker</source>
        <translation>カラーランプピッカー</translation>
    </message>
    <message>
        <location filename="../ui/shade_ramp_picker.py" line="152"/>
        <source>Shades (toward black)</source>
        <translation>シェード (黒に向かって)</translation>
    </message>
    <message>
        <location filename="../ui/shade_ramp_picker.py" line="153"/>
        <source>Tints (toward white)</source>
        <translation>ティント (白に向かって)</translation>
    </message>
    <message>
        <location filename="../ui/shade_ramp_picker.py" line="154"/>
        <source>Tones (toward grey)</source>
        <translation>トーン (グレーに向かって)</translation>
    </message>
    <message>
        <location filename="../ui/shade_ramp_picker.py" line="156"/>
        <source>Add to Palette</source>
        <translation>パレットに追加</translation>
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
        <translation>共有プロジェクト</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="145"/>
        <source>Member %1 is already in the roster.</source>
        <translation>メンバー %1 は既にメンバー一覧に含まれています。</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/shared_projects_panel.py" line="153"/>
        <source>A shared project may have at most %n members.</source>
        <translation>
            <numerusform>共有プロジェクトのメンバーは最大 %n 人です。</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="184"/>
        <source>Enter a shared-project name first.</source>
        <translation>先に共有プロジェクト名を入力してください。</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="191"/>
        <source>Add at least one member before sharing.</source>
        <translation>共有する前に、メンバーを 1 人以上追加してください。</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="245"/>
        <source>Owner</source>
        <translation>オーナー</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="246"/>
        <source>Editor</source>
        <translation>編集者</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="247"/>
        <source>Viewer</source>
        <translation>閲覧者</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="252"/>
        <source>Shared projects</source>
        <translation>共有プロジェクト</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="253"/>
        <source>Shared-project name:</source>
        <translation>共有プロジェクト名:</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="254"/>
        <source>e.g. team-sprite</source>
        <translation>例: team-sprite</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="255"/>
        <source>Shared-project name</source>
        <translation>共有プロジェクト名</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="256"/>
        <location filename="../ui/shared_projects_panel.py" line="257"/>
        <source>Member id to invite</source>
        <translation>招待するメンバー ID</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="258"/>
        <source>Member role</source>
        <translation>メンバーの役割</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="261"/>
        <source>Add Member</source>
        <translation>メンバーを追加</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="262"/>
        <source>Add member to roster</source>
        <translation>メンバーを一覧に追加</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="263"/>
        <source>Roster to share</source>
        <translation>共有するメンバー一覧</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="264"/>
        <source>Current members</source>
        <translation>現在のメンバー</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="265"/>
        <source>Remove</source>
        <translation>削除</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="266"/>
        <source>Remove selected member</source>
        <translation>選択したメンバーを削除</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="267"/>
        <source>Share / Update</source>
        <translation>共有 / 更新</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="268"/>
        <source>Share or update the project</source>
        <translation>プロジェクトを共有または更新</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="269"/>
        <source>Member</source>
        <translation>メンバー</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="269"/>
        <source>Role</source>
        <translation>役割</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="272"/>
        <source>Editable member roster</source>
        <translation>編集可能なメンバー一覧</translation>
    </message>
    <message>
        <location filename="../ui/shared_projects_panel.py" line="273"/>
        <source>Shared member list</source>
        <translation>共有メンバー一覧</translation>
    </message>
</context>
<context>
    <name>Symmetry_Panel</name>
    <message>
        <location filename="../ui/symmetry_panel.py" line="158"/>
        <source>Off</source>
        <extracomment>Emitted with the newly selected :class:`SymmetryAxis`. Emitted with the mirror centre as ``Optional[Tuple[int, int]]`` once the user edits a position spinbox (``None`` = unset, ``mirror`` defaults to the canvas centre itself, CL-9). Never emitted from programmatic :meth:`set_canvas_size` calls, so a resize alone never fabricates a user-authored position. Axis order shown in the combo (value stored in the item&apos;s user data).</extracomment>
        <translation>オフ</translation>
    </message>
    <message>
        <location filename="../ui/symmetry_panel.py" line="159"/>
        <source>Vertical</source>
        <translation>垂直</translation>
    </message>
    <message>
        <location filename="../ui/symmetry_panel.py" line="160"/>
        <source>Horizontal</source>
        <translation>水平</translation>
    </message>
    <message>
        <location filename="../ui/symmetry_panel.py" line="161"/>
        <source>Both</source>
        <translation>両方</translation>
    </message>
    <message>
        <location filename="../ui/symmetry_panel.py" line="162"/>
        <source>Diagonal</source>
        <translation>斜め</translation>
    </message>
    <message>
        <location filename="../ui/symmetry_panel.py" line="166"/>
        <source>Symmetry</source>
        <translation>対称</translation>
    </message>
    <message>
        <location filename="../ui/symmetry_panel.py" line="167"/>
        <source>Axis position</source>
        <translation>軸の位置</translation>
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
        <translation>中央にリセット</translation>
    </message>
    <message>
        <location filename="../ui/symmetry_panel.py" line="171"/>
        <source>Symmetry axis panel</source>
        <translation>対称軸パネル</translation>
    </message>
    <message>
        <location filename="../ui/symmetry_panel.py" line="172"/>
        <source>Symmetry axis</source>
        <translation>対称軸</translation>
    </message>
    <message>
        <location filename="../ui/symmetry_panel.py" line="173"/>
        <source>Symmetry axis position X</source>
        <translation>対称軸の位置 X</translation>
    </message>
    <message>
        <location filename="../ui/symmetry_panel.py" line="174"/>
        <source>Symmetry axis position Y</source>
        <translation>対称軸の位置 Y</translation>
    </message>
    <message>
        <location filename="../ui/symmetry_panel.py" line="176"/>
        <source>Reset symmetry axis position to centre</source>
        <translation>対称軸の位置を中央にリセット</translation>
    </message>
</context>
<context>
    <name>Tag_Dialog</name>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="150"/>
        <location filename="../ui/frame_tags_panel.py" line="192"/>
        <source>Tag colour</source>
        <translation>タグの色</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="179"/>
        <source>Frame Tag</source>
        <translation>フレームタグ</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="180"/>
        <source>Name</source>
        <translation>名前</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="181"/>
        <source>From frame</source>
        <translation>開始フレーム</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="182"/>
        <source>To frame</source>
        <translation>終了フレーム</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="183"/>
        <source>Mode</source>
        <translation>モード</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="184"/>
        <source>Repeat (0 = infinite)</source>
        <translation>繰り返し (0 = 無限)</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="185"/>
        <source>Colour</source>
        <translation>色</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="186"/>
        <source>Tag name</source>
        <translation>タグ名</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="187"/>
        <source>Tag start frame</source>
        <translation>タグの開始フレーム</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="188"/>
        <source>Tag end frame</source>
        <translation>タグの終了フレーム</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="189"/>
        <source>Tag playback mode</source>
        <translation>タグの再生モード</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="190"/>
        <source>Tag repeat count</source>
        <translation>タグの繰り返し回数</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="191"/>
        <source>Colour…</source>
        <translation>色…</translation>
    </message>
</context>
<context>
    <name>Tile_Edit_Dialog</name>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="193"/>
        <source>Edit Tile</source>
        <translation>タイルを編集</translation>
    </message>
</context>
<context>
    <name>Tilemap_Canvas</name>
    <message>
        <location filename="../ui/tilemap_canvas.py" line="734"/>
        <source>Auto-tile</source>
        <extracomment>Initial scene window (px) for a fresh infinite map; grows to include stamps. Edge (px) of one checker square drawn behind the map (presentation-only). Platform name Qt reports with no windowing system (keep the raster viewport). MiB budget of the chunk pixmap LRU (D1). A 16x16 chunk at 16 px tiles is a 256x256 RGBA pixmap (~256 KiB), so ~128 MiB keeps a large working set resident while staying bounded on an infinite / fully filled map. Presentation/resource sizing (like frame_cache&apos;s budget), so it lives here in ui/, not logic/constants. Max cold chunks rendered *inline* per paint before the rest stream off-thread (D4). A cold chunk is ~0.84 ms (measured), so a handful stays well under the 16 ms budget and keeps a stamp / small pan instant; a full cold viewport streams. Bounded wait (ms) for an in-flight off-thread chunk render to finish on rebind / window close before the pool is torn down (mirrors canvas_scene&apos;s shutdown wait). Emitted after a layer&apos;s auto-tile mode changes (drives the panel checkbox). Emitted when a stamp/fill is refused because the tilemap has no tileset bound yet (CI-red field defect, 2026-08-24: the original FIX 5 routed this refusal through a blocking ``QMessageBox.warning``, which hangs a headless parallel worker with nothing to dismiss it). Follows the ``Canvas_View.lockedLayerEditRejected`` precedent exactly -- a signal the shell surfaces non-blockingly, never a modal, for a refusal reachable from a plain mouse gesture. Emitted when a stamp/fill is refused because no tile is selected as the active brush (a tileset IS bound; the brush gid is 0). Kept distinct from ``noTilesetBoundRejected`` so the shell shows the honest message for each case, exactly as the two ``_warn_no_active_brush`` branches already did. Emitted with the picked RGBA tuple when a plain wheel notch / an unmodified middle click travels the shared Favourites cursor (REQ-IS-UI-008/-012). Mirrors ``Canvas_View.colorPicked`` — the tilemap has no colour of its own to paint with, but the app-wide active colour/palette state is shared across every surface. A middle press awaiting the click/drag verdict — see ``Canvas_View._middle_pending`` (REQ-IS-UI-011); same behaviour here. The persisted Favourites model bound via :meth:`set_favourites_model` ``None`` until the shell binds one.</extracomment>
        <translation>オートタイル</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_canvas.py" line="997"/>
        <source>Stamp</source>
        <translation>スタンプ</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_canvas.py" line="1003"/>
        <source>Stamp Tile</source>
        <translation>タイルをスタンプ</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_canvas.py" line="1013"/>
        <source>Erase</source>
        <translation>消去</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_canvas.py" line="1019"/>
        <source>Erase Tile</source>
        <translation>タイルを消去</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_canvas.py" line="1038"/>
        <source>Fill</source>
        <translation>塗りつぶし</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_canvas.py" line="1044"/>
        <source>Fill Rectangle</source>
        <translation>矩形を塗りつぶし</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_canvas.py" line="1102"/>
        <source>Tilemap canvas</source>
        <translation>タイルマップキャンバス</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_canvas.py" line="1105"/>
        <source>Tilemap: left-click to stamp/erase/fill, middle-drag to pan, H/V flip, R rotate</source>
        <translation>タイルマップ: 左クリックでスタンプ/消去/塗りつぶし、中ボタンのドラッグでパン、H/V で反転、R で回転</translation>
    </message>
</context>
<context>
    <name>Tilemap_Layer_Panel</name>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="175"/>
        <source>Layer %1</source>
        <extracomment>Emitted with the active layer index (view state, no undo). Emitted when the auto-tile checkbox is toggled (canvas builds the ruleset).</extracomment>
        <translation>レイヤー %1</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="180"/>
        <location filename="../ui/tilemap_layer_panel.py" line="186"/>
        <location filename="../ui/tilemap_layer_panel.py" line="297"/>
        <source>Add Layer</source>
        <translation>レイヤーを追加</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="197"/>
        <location filename="../ui/tilemap_layer_panel.py" line="203"/>
        <location filename="../ui/tilemap_layer_panel.py" line="298"/>
        <source>Remove Layer</source>
        <translation>レイヤーを削除</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="236"/>
        <location filename="../ui/tilemap_layer_panel.py" line="242"/>
        <source>Reorder Layer</source>
        <translation>レイヤーを並べ替え</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="259"/>
        <source>Layer Visibility</source>
        <translation>レイヤーの表示</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="265"/>
        <source>Toggle Layer Visibility</source>
        <translation>レイヤーの表示を切り替え</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="291"/>
        <source>Tilemap layers panel</source>
        <translation>タイルマップレイヤーパネル</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="292"/>
        <source>Layer actions</source>
        <translation>レイヤー操作</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="293"/>
        <source>Tilemap layers</source>
        <translation>タイルマップレイヤー</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="295"/>
        <source>Ordered map layers; tick to show/hide, top layer first</source>
        <translation>順序付きのマップレイヤー (チェックで表示/非表示、一番上のレイヤーが先頭)</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="299"/>
        <source>Move Up</source>
        <translation>上へ移動</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="300"/>
        <source>Move Down</source>
        <translation>下へ移動</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="301"/>
        <source>Auto-tile (Blob-47)</source>
        <translation>オートタイル (Blob-47)</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="303"/>
        <source>Resolve tile edges automatically from neighbours</source>
        <translation>隣接するタイルに合わせて、タイルの端を自動的に選択</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_layer_panel.py" line="305"/>
        <source>Auto-tile toggle</source>
        <translation>オートタイルの切り替え</translation>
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
        <translation>タイルの幅</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="221"/>
        <location filename="../ui/tileset_editor_panel.py" line="430"/>
        <location filename="../ui/tileset_editor_panel.py" line="438"/>
        <source>Tile height</source>
        <translation>タイルの高さ</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="224"/>
        <location filename="../ui/tileset_editor_panel.py" line="439"/>
        <source>Tile margin</source>
        <translation>タイルの余白</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="227"/>
        <location filename="../ui/tileset_editor_panel.py" line="440"/>
        <source>Tile spacing</source>
        <translation>タイルの間隔</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="318"/>
        <source>Tile %1</source>
        <translation>タイル %1</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="371"/>
        <location filename="../ui/tileset_editor_panel.py" line="377"/>
        <source>Re-slice Tileset</source>
        <translation>タイルセットを再分割</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="395"/>
        <location filename="../ui/tileset_editor_panel.py" line="401"/>
        <source>Edit Tile</source>
        <translation>タイルを編集</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="428"/>
        <source>Tileset editor panel</source>
        <translation>タイルセットエディターパネル</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="431"/>
        <source>Margin</source>
        <translation>余白</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="432"/>
        <source>Spacing</source>
        <translation>間隔</translation>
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
        <translation>再分割</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="442"/>
        <source>Re-slice the source image</source>
        <translation>元の画像を再分割</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="443"/>
        <source>Re-slice tileset</source>
        <translation>タイルセットを再分割</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="444"/>
        <source>Edit Tile…</source>
        <translation>タイルを編集…</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="445"/>
        <source>Paint into the selected source tile</source>
        <translation>選択した元のタイルに描画</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="446"/>
        <source>Edit selected tile</source>
        <translation>選択したタイルを編集</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="447"/>
        <source>Tileset tiles</source>
        <translation>タイルセットのタイル</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="449"/>
        <source>Sliced tiles in row-major order; click to select for stamping</source>
        <translation>分割されたタイルを行優先の順に表示 (クリックしてスタンプ用に選択)</translation>
    </message>
</context>
<context>
    <name>Timelapse_Controls</name>
    <message numerus="yes">
        <location filename="../ui/timelapse_controls.py" line="459"/>
        <source>%n frame(s) were dropped because the edits they recorded were undone and replaced.</source>
        <extracomment>A Document -&gt; RGBA ``ndarray`` renderer (e.g. wrapping ``blend.composite_stack``), injected by the host rather than authored here (S11 — no domain/composite maths in this widget). Returns the currently active document for a bound ``QUndoStack`` (S11 — this widget reads it, it never derives it). Emitted with the current frame count after a record / load / reset. Emitted with one reconstructed RGBA ``ndarray`` per displayed frame, whichever substrate served it (in-session or a loaded payload). Emitted ``True`` while document edits must be refused (playing or paused mid-sequence), ``False`` once playback stops or completes. Emitted with the number of frames dropped by a discarded branch (REQ-P9-UI-021), once per occurrence. The per-recording identity half (REQ-P9-LOGIC-022; plan §10.1) — one :mod:`secrets` draw, minted once per recording (here, and again on every :meth:`reset`). Never an adversarial-strength token (``TIMELAPSE_RECORDING_ID_BYTES``&apos; own docstring): it only has to not collide, and it is paid for on every frame. The monotone ordinal half — only ever ``+= 1``, never reset, rewound, or derived from ``len(session.frames)``: every rewrite path rebuilds the frames *tuple*, and a counter living inside it would rewind with it (plan §10.1). The plain-function slot connected to the bound stack&apos;s ``indexChanged``: kept so :meth:`bind_undo_stack` can disconnect exactly it. It reaches this widget only through a weak reference, so the stack never holds a bound method of this widget (a bound method connected to a stack the widget does not own is a teardown hazard; a plain function is the measured-safe shape). The id of the document this session was recorded against (REQ-P9-UI-020) — ``None`` until the first frame is recorded. The id of the document currently bound (the active tab). stack index -&gt; the FrameId minted the last time that index was reached forward (plan §10.2). On every forward index change to ``i``, every entry with key ``&gt;= i`` is evicted **before** any new mint — an event-time observation, exact because nothing has been reused yet, never a resolution-time inference from a count. Its value set is both the surviving-identity set passed to :func:`~pixelart_creator.logic.timelapse.drop_discarded` and the live HISTORY extent handed to :class:`~pixelart_creator.ui.timelapse_playback.History_Document_Provider`. Set by :meth:`load_reopened_recording` when reviewing a loaded, cross-session payload rather than the live in-session history. ``True`` only while this widget is itself driving the bound ``QUndoStack`` through a provider (a historical render or a save&apos;s payload snapshot pass) — every ``indexChanged`` this causes is this widget&apos;s own bookkeeping, never a user commit, and must not be recorded or misread as a discard boundary (D1 fix; see ``_render_all``/``_build_payload_tables``).</extracomment>
        <translation>
            <numerusform>記録されていた編集が取り消されて置き換えられたため、%n フレームが破棄されました。</numerusform>
        </translation>
    </message>
    <message>
        <source>Recording stopped</source>
        <translation type="vanished">記録を停止しました</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="495"/>
        <source>Recording was stopped because it reached the maximum number of frames. The frames already recorded are kept. Save this recording, or reset it to start a new one.</source>
        <translation>最大フレーム数に達したため、記録を停止しました。記録済みのフレームは保持されています。この記録を保存するか、リセットして新しい記録を開始してください。</translation>
    </message>
    <message>
        <source>Different document</source>
        <translation type="vanished">別のドキュメント</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="569"/>
        <source>This recording belongs to a different document. Switch to that document to resume it, or reset first to start a new one here.</source>
        <translation>この記録は別のドキュメントのものです。再開するにはそのドキュメントに切り替えるか、先にリセットしてここで新しい記録を開始してください。</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="586"/>
        <source>Save Timelapse</source>
        <translation>タイムラプスを保存</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="588"/>
        <location filename="../ui/timelapse_controls.py" line="702"/>
        <source>Timelapse (*.pixtimelapse)</source>
        <translation>タイムラプス (*.pixtimelapse)</translation>
    </message>
    <message>
        <source>Save failed</source>
        <translation type="vanished">保存に失敗しました</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="599"/>
        <source>This recording could not be saved because a recorded state could not be reconstructed from the current history.</source>
        <translation>現在の履歴から記録済みの状態を再構築できなかったため、この記録を保存できませんでした。</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="617"/>
        <source>This recording was not saved because it is too large. Nothing was written. Discard some frames and try again.</source>
        <translation>この記録は大きすぎるため保存されませんでした。何も書き込まれていません。フレームをいくつか破棄してから、もう一度やり直してください。</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="634"/>
        <source>This recording could not be saved. The file could not be written, or its data could not be encoded.</source>
        <translation>この記録を保存できませんでした。ファイルを書き込めなかったか、データをエンコードできませんでした。</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="700"/>
        <source>Open Timelapse</source>
        <translation>タイムラプスを開く</translation>
    </message>
    <message>
        <source>Open failed</source>
        <translation type="vanished">開くのに失敗しました</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="719"/>
        <source>This file could not be opened. It is missing, unreadable, or not a valid timelapse recording.</source>
        <translation>このファイルを開けませんでした。ファイルが見つからないか、読み取れないか、有効なタイムラプス記録ではありません。</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="778"/>
        <source>There is nothing recorded to play yet.</source>
        <translation>再生できる記録がまだありません。</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="785"/>
        <source>This recording belongs to a different document. Switch to that document to play it.</source>
        <translation>この記録は別のドキュメントのものです。再生するにはそのドキュメントに切り替えてください。</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="790"/>
        <source>Playback is not available yet.</source>
        <translation>まだ再生できません。</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="806"/>
        <source>This recording was saved in a form that cannot be replayed.</source>
        <translation>この記録は再生できない形式で保存されています。</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="811"/>
        <source>This recording&apos;s saved data is incomplete and cannot be fully replayed.</source>
        <translation>この記録の保存データが不完全なため、完全には再生できません。</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="817"/>
        <source>Some recorded frames are no longer reachable in the current history and cannot be played.</source>
        <translation>記録されたフレームの一部が現在の履歴で到達できなくなっているため、再生できません。</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="822"/>
        <source>This recording&apos;s history no longer matches; it cannot be replayed from here.</source>
        <translation>この記録の履歴が一致しなくなったため、ここから再生することはできません。</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="836"/>
        <source>This recording was saved in an earlier form whose frames cannot be told apart reliably, so it will not be replayed.</source>
        <translation>この記録は、フレームを確実に区別できない以前の形式で保存されているため、再生されません。</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="839"/>
        <source>This recording cannot be played.</source>
        <translation>この記録は再生できません。</translation>
    </message>
    <message>
        <source>Cannot play</source>
        <translation type="vanished">再生できません</translation>
    </message>
    <message>
        <source>Playback failed</source>
        <translation type="vanished">再生に失敗しました</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="493"/>
        <source>Recording Stopped</source>
        <translation>記録を停止しました</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="567"/>
        <source>Different Document</source>
        <translation>別のドキュメント</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="597"/>
        <location filename="../ui/timelapse_controls.py" line="615"/>
        <location filename="../ui/timelapse_controls.py" line="632"/>
        <source>Save Failed</source>
        <translation>保存に失敗しました</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="717"/>
        <source>Open Failed</source>
        <translation>開くことに失敗しました</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="869"/>
        <source>Cannot Play</source>
        <translation>再生できません</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="877"/>
        <source>Playback Failed</source>
        <translation>再生に失敗しました</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="878"/>
        <source>This recording could not be replayed.</source>
        <translation>この記録を再生できませんでした。</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="965"/>
        <source>Frame {0} of {1}</source>
        <translation>フレーム {0} / {1}</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="970"/>
        <source>Recorded frames: {0}</source>
        <translation>記録済みフレーム: {0}</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="1002"/>
        <source>Stop Recording</source>
        <translation>記録を停止</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="1002"/>
        <source>Record</source>
        <translation>記録</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="1007"/>
        <source>Pause</source>
        <translation>一時停止</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="1007"/>
        <source>Play</source>
        <translation>再生</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="1011"/>
        <source>Timelapse</source>
        <translation>タイムラプス</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="1012"/>
        <source>Timelapse controls</source>
        <translation>タイムラプスのコントロール</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="1013"/>
        <source>Save…</source>
        <translation>保存…</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="1014"/>
        <source>Open…</source>
        <translation>開く…</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="1015"/>
        <source>Stop</source>
        <translation>停止</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="1016"/>
        <source>Timelapse position</source>
        <translation>タイムラプスの位置</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="1017"/>
        <source>Playback speed</source>
        <translation>再生速度</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="1022"/>
        <source>Playback refusal reason</source>
        <translation>再生できない理由</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_controls.py" line="1023"/>
        <source>Recorded frame count</source>
        <translation>記録済みフレーム数</translation>
    </message>
</context>
<context>
    <name>Timelapse_Frame_View</name>
    <message>
        <location filename="../ui/timelapse_frame_view.py" line="52"/>
        <location filename="../ui/timelapse_frame_view.py" line="116"/>
        <source>Reopened recording — not the current document</source>
        <translation>再度開いた記録 — 現在のドキュメントではありません</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_frame_view.py" line="110"/>
        <source>Reopened Recording</source>
        <translation>再度開いた記録</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_frame_view.py" line="111"/>
        <source>Reopened timelapse recording</source>
        <translation>再度開いたタイムラプスの記録</translation>
    </message>
    <message>
        <location filename="../ui/timelapse_frame_view.py" line="113"/>
        <source>Reopened recording — this is not your current document</source>
        <translation>再度開いた記録 — これは現在のドキュメントではありません</translation>
    </message>
</context>
<context>
    <name>Timeline_Grid_View</name>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="555"/>
        <source>Toggle Cel Visibility</source>
        <extracomment>Emitted with the frame index a selection (of any kind) settled on (REQ-P5-UI-023). Pushes no command. Emitted with the ``layer_id`` a cell/row-header selection settled on (REQ-P5-UI-023). Pushes no command. Emitted with the frame index the cursor is scrubbing over during a body drag away from any occupied cell (REQ-P5-UI-025). Pushes no command. Emitted when a Ctrl+right-click removal was refused because the target document has only one frame left (D-22). ``Document._ensure_frame_removable`` is the single, unconditional owner of that invariant; this view asks the bound document itself (``len(document.frames)``) rather than keeping a second, independently-maintained notion of &quot;removable&quot; — so the two can never drift apart. Pushes no command; the gesture stays inert.</extracomment>
        <translation>セルの表示を切り替え</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="591"/>
        <source>Create Cel Here</source>
        <translation>ここにセルを作成</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="593"/>
        <source>Create a new drawing on this track in this frame</source>
        <translation>このフレームのこのトラックに新しい描画を作成</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="611"/>
        <source>Create Cel</source>
        <translation>セルを作成</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="644"/>
        <source>Remove Frame</source>
        <translation>フレームを削除</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="668"/>
        <source>Reorder Frame</source>
        <translation>フレームを並べ替え</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="831"/>
        <source>Copy Cel</source>
        <translation>セルをコピー</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="831"/>
        <source>Move Cel</source>
        <translation>セルを移動</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="854"/>
        <source>Timeline grid</source>
        <translation>タイムライングリッド</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="857"/>
        <source>Frames as columns, layer tracks as rows; drag a header to reorder, drag a drawing to move it (hold Ctrl to copy), or open the context menu on an empty cell to create a cel there</source>
        <translation>フレームを列、レイヤートラックを行として表示 (ヘッダーのドラッグで並べ替え、描画のドラッグで移動、Ctrl キーを押したままドラッグでコピー、空のセルのコンテキストメニューでセルを作成)</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="862"/>
        <source>Frame headers</source>
        <translation>フレームヘッダー</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="863"/>
        <source>Layer track headers</source>
        <translation>レイヤートラックヘッダー</translation>
    </message>
</context>
<context>
    <name>Timeline_Panel</name>
    <message>
        <location filename="../ui/timeline_panel.py" line="274"/>
        <source>Frame %1</source>
        <extracomment>Index of the strip surface in the cell-surface QStackedWidget — the default (REQ-P5-UI-020: &quot;the strip is the default&quot;). Not a domain constant (Article II does not reach a fixed widget-stack index); grouped with the other presentation literals this module already carries. Longest edge (px) of a cached per-cell frame thumbnail. Presentation-only sizing (like ``_SWATCH_PX`` in ``main_window``); the resident buffer is never culled — only the small display thumbnail is downscaled (F7). Ceiling for the per-frame duration spin box (ms). A presentation-only cap on how high the editor spins (like ``_THUMBNAIL_EDGE``); it is NOT a domain tuning value — the authoritative bound is the logic ``make_set_frame_duration_command`` positive-int guard, which alone validates. Emitted with the frame index a click/keyboard selected (settled — onion on). Emitted with the frame index the cursor is dragging over (scrub — onion off). Emitted with a ``layer_id`` the grid cell surface&apos;s selection settled on (REQ-P5-UI-023, BF-G1); the strip has no layer axis and never emits this.</extracomment>
        <translation>フレーム %1</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="282"/>
        <source>Frame %1 — %2 ms</source>
        <translation>フレーム %1 — %2 ms</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="396"/>
        <location filename="../ui/timeline_panel.py" line="515"/>
        <source>Add Frame</source>
        <translation>フレームを追加</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="408"/>
        <location filename="../ui/timeline_panel.py" line="517"/>
        <source>Remove Frame</source>
        <translation>フレームを削除</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="419"/>
        <location filename="../ui/timeline_panel.py" line="519"/>
        <source>Duplicate Frame</source>
        <translation>フレームを複製</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="452"/>
        <source>Reorder Frame</source>
        <translation>フレームを並べ替え</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="468"/>
        <source>Set Frame Duration</source>
        <translation>フレームの表示時間を設定</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="509"/>
        <source>Timeline panel</source>
        <translation>タイムラインパネル</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="510"/>
        <source>Frame actions</source>
        <translation>フレーム操作</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="511"/>
        <source>Frame strip</source>
        <translation>フレームストリップ</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="513"/>
        <source>Frames left-to-right in playback order; drag to reorder</source>
        <translation>フレームを再生順に左から右へ表示 (ドラッグで並べ替え)</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="516"/>
        <source>Insert a new frame after the active one</source>
        <translation>現在のフレームの後に新しいフレームを挿入</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="518"/>
        <source>Delete the active frame</source>
        <translation>現在のフレームを削除</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="521"/>
        <source>Insert a copy of the active frame after it</source>
        <translation>現在のフレームのコピーをその後に挿入</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="523"/>
        <source>Grid View</source>
        <translation>グリッドビュー</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="525"/>
        <source>Show frames and layer tracks as a grid instead of a strip</source>
        <translation>ストリップの代わりに、フレームとレイヤートラックをグリッドで表示</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="527"/>
        <source>Timeline cell surface</source>
        <translation>タイムラインのセル表示</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="528"/>
        <source>Duration</source>
        <translation>表示時間</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="530"/>
        <source> ms</source>
        <translation> ms</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="531"/>
        <source>Frame duration</source>
        <translation>フレームの表示時間</translation>
    </message>
    <message>
        <location filename="../ui/timeline_panel.py" line="533"/>
        <source>Display time of the active frame, in milliseconds</source>
        <translation>現在のフレームの表示時間 (ミリ秒)</translation>
    </message>
</context>
<context>
    <name>User_Guide_Dialog</name>
    <message>
        <location filename="../ui/user_guide.py" line="519"/>
        <source>Could not load this topic:

%1</source>
        <extracomment>Qt roles that would resolve an anchor to the network or the local filesystem; the viewer is fully offline (REQ-UG-UI-007), so a click on such a link is a no-op — it is never fetched. The UserRole slot carrying a topic id on a ToC / results item. The in-guide markdown image URL the mark resolves against. The guide pages reference the mark as ``![PixelArt Creator](pac-logo.png)`` under this EXACT string -- it is the contract between the content and this widget&apos;s document-resource registration; do not change it here. A reader callable: a bundle-relative content ref -&gt; the Markdown text. Defaults to the defensive ``data`` reader; injectable so headless tests can substitute a fixture reader without touching the real bundle. A locale provider: returns the active UI locale code (e.g. ``&quot;en&quot;``). Defaults to the guide&apos;s default locale; the main window passes the LanguageManager&apos;s ``current_language`` so content follows the UI language (REQ-UG-UI-011 / CL-3). Qt&apos;s scale for a char format&apos;s font-size adjustment (``+1`` is 1.2 times the base size, ``+2`` 1.5, ``+3`` 2.0); the markdown importer gives a heading the adjustment ``4 - level``. Used to find the size a heading would be drawn at, so it can be rounded to a whole multiple of the pixel font&apos;s em. Emitted when the hidden logo switch is toggled (the new on/off state), so the owner can remember it (``REQ-VI-UI-017``).</extracomment>
        <translation>このトピックを読み込めませんでした:

%1</translation>
    </message>
    <message>
        <location filename="../ui/user_guide.py" line="578"/>
        <source>The User Guide content could not be loaded:

%1</source>
        <translation>ユーザーガイドの内容を読み込めませんでした:

%1</translation>
    </message>
    <message>
        <location filename="../ui/user_guide.py" line="581"/>
        <source>The User Guide content could not be loaded.</source>
        <translation>ユーザーガイドの内容を読み込めませんでした。</translation>
    </message>
    <message>
        <location filename="../ui/user_guide.py" line="721"/>
        <location filename="../ui/user_guide.py" line="722"/>
        <source>User Guide</source>
        <translation>ユーザーガイド</translation>
    </message>
    <message>
        <location filename="../ui/user_guide.py" line="723"/>
        <source>Search the guide…</source>
        <translation>ガイドを検索…</translation>
    </message>
    <message>
        <location filename="../ui/user_guide.py" line="724"/>
        <source>Search the guide</source>
        <translation>ガイドを検索</translation>
    </message>
    <message>
        <location filename="../ui/user_guide.py" line="725"/>
        <source>Guide contents</source>
        <translation>ガイドの目次</translation>
    </message>
    <message>
        <location filename="../ui/user_guide.py" line="726"/>
        <source>Search results</source>
        <translation>検索結果</translation>
    </message>
    <message>
        <location filename="../ui/user_guide.py" line="727"/>
        <source>Guide content</source>
        <translation>ガイドの内容</translation>
    </message>
</context>
<context>
    <name>Vanishing_Point_Dialog</name>
    <message>
        <location filename="../ui/vanishing_point_dialog.py" line="156"/>
        <source>1-point</source>
        <translation>1 点透視</translation>
    </message>
    <message>
        <location filename="../ui/vanishing_point_dialog.py" line="157"/>
        <source>2-point</source>
        <translation>2 点透視</translation>
    </message>
    <message>
        <location filename="../ui/vanishing_point_dialog.py" line="158"/>
        <source>3-point</source>
        <translation>3 点透視</translation>
    </message>
    <message>
        <location filename="../ui/vanishing_point_dialog.py" line="162"/>
        <source>Configure Perspective</source>
        <translation>パースを設定</translation>
    </message>
    <message>
        <location filename="../ui/vanishing_point_dialog.py" line="163"/>
        <source>Vanishing points</source>
        <translation>消失点</translation>
    </message>
    <message>
        <location filename="../ui/vanishing_point_dialog.py" line="164"/>
        <source>Horizon Y</source>
        <translation>水平線 Y</translation>
    </message>
    <message>
        <location filename="../ui/vanishing_point_dialog.py" line="165"/>
        <source>Vanishing-point mode</source>
        <translation>消失点モード</translation>
    </message>
    <message>
        <location filename="../ui/vanishing_point_dialog.py" line="166"/>
        <source>Horizon Y position</source>
        <translation>水平線の Y 位置</translation>
    </message>
    <message>
        <location filename="../ui/vanishing_point_dialog.py" line="170"/>
        <source>Vanishing point {n}</source>
        <translation>消失点 {n}</translation>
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
        <translation>消失点 {n} の X</translation>
    </message>
    <message>
        <location filename="../ui/vanishing_point_dialog.py" line="178"/>
        <source>Vanishing point {n} Y</source>
        <translation>消失点 {n} の Y</translation>
    </message>
    <message>
        <location filename="../ui/vanishing_point_dialog.py" line="182"/>
        <source>OK</source>
        <translation>OK</translation>
    </message>
    <message>
        <location filename="../ui/vanishing_point_dialog.py" line="185"/>
        <source>Cancel</source>
        <translation>キャンセル</translation>
    </message>
</context>
<context>
    <name>Version_History_Browser</name>
    <message>
        <location filename="../ui/version_history_browser.py" line="169"/>
        <source>Select a version to restore.</source>
        <extracomment>Column order of the version tree (presentation-only layout, not a domain value). QSS role-selector property (never a hard-coded colour): the status label carries the computed :class:`SyncState` as a dynamic property so BOTH themes can style it by role (``QLabel[syncState=&quot;diverged&quot;]`` etc.) — see D-13.</extracomment>
        <translation>復元するバージョンを選択してください。</translation>
    </message>
    <message numerus="yes">
        <location filename="../ui/version_history_browser.py" line="174"/>
        <source>Version %1 — %n bytes (created marker %3).</source>
        <translation>
            <numerusform>バージョン %1 — %n バイト (作成時のマーカー %3)。</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="185"/>
        <source>Up to date with the cloud.</source>
        <translation>クラウドと同じ最新の状態です。</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="187"/>
        <source>Local changes have not been saved to the cloud yet.</source>
        <translation>ローカルの変更はまだクラウドに保存されていません。</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="189"/>
        <source>A newer version exists in the cloud.</source>
        <translation>クラウドに新しいバージョンがあります。</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="190"/>
        <source>Local and cloud history have diverged.</source>
        <translation>ローカルとクラウドの履歴が分岐しています。</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="195"/>
        <source>Cloud Version History</source>
        <translation>クラウドのバージョン履歴</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="198"/>
        <source>Prior cloud saves, oldest first. Restoring opens the chosen version in a new tab — your current work is not overwritten.</source>
        <translation>以前のクラウド保存を古い順に表示します。復元すると、選択したバージョンが新しいタブで開き、現在の作業は上書きされません。</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="203"/>
        <source>Cloud sync status</source>
        <translation>クラウド同期の状態</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="206"/>
        <source>Version</source>
        <translation>バージョン</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="207"/>
        <source>Marker</source>
        <translation>マーカー</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="208"/>
        <source>Size (bytes)</source>
        <translation>サイズ (バイト)</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="209"/>
        <source>Pinned</source>
        <translation>固定済み</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="210"/>
        <source>Parent</source>
        <translation>親</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="213"/>
        <source>Yes</source>
        <translation>はい</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="214"/>
        <source>No</source>
        <translation>いいえ</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="222"/>
        <source>Restore</source>
        <translation>復元</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="223"/>
        <source>Cloud version list</source>
        <translation>クラウドのバージョン一覧</translation>
    </message>
    <message>
        <location filename="../ui/version_history_browser.py" line="224"/>
        <source>Restore selected version</source>
        <translation>選択したバージョンを復元</translation>
    </message>
</context>
<context>
    <name>_Node_Row</name>
    <message>
        <location filename="../ui/layer_panel.py" line="182"/>
        <source>Ref</source>
        <extracomment>A node address in the frame tree — the logic index path used by the document layer ops (top-level index, then indices descending through nested groups). A fully-shown mask (opaque alpha everywhere ⇒ no modulation, LOGIC-012).</extracomment>
        <translation>リファレンス</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="184"/>
        <source>Mask</source>
        <translation>マスク</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="186"/>
        <source>Smart</source>
        <translation>スマート</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="198"/>
        <source>Toggle Visibility</source>
        <translation>表示を切り替え</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="207"/>
        <source>Toggle Lock</source>
        <translation>ロックを切り替え</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="219"/>
        <source>Set Blend Mode</source>
        <translation>ブレンドモードを設定</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="253"/>
        <source>Set Opacity</source>
        <translation>不透明度を設定</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="259"/>
        <source>V</source>
        <translation>V</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="260"/>
        <source>Toggle layer visibility</source>
        <translation>レイヤーの表示を切り替え</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="261"/>
        <source>Visibility</source>
        <translation>表示</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="262"/>
        <source>L</source>
        <translation>L</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="263"/>
        <source>Lock layer against painting</source>
        <translation>描画できないようにレイヤーをロック</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="264"/>
        <source>Lock</source>
        <translation>ロック</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="265"/>
        <source>Layer name</source>
        <translation>レイヤー名</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="266"/>
        <source>Layer flags</source>
        <translation>レイヤーのフラグ</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="267"/>
        <source>Layer opacity</source>
        <translation>レイヤーの不透明度</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="268"/>
        <source>Opacity</source>
        <translation>不透明度</translation>
    </message>
    <message>
        <location filename="../ui/layer_panel.py" line="269"/>
        <location filename="../ui/layer_panel.py" line="270"/>
        <source>Blend mode</source>
        <translation>ブレンドモード</translation>
    </message>
</context>
<context>
    <name>_Project_Prefs_Menu</name>
    <message>
        <location filename="../ui/project_prefs_actions.py" line="72"/>
        <source>Ask me every time</source>
        <extracomment>A domain wider than this renders as a nested exclusive submenu rather than a single checkable action (plan §3.4) — a plain boolean-shaped preference (ask / suppressed) keeps the shipped single-checkbox rendering. Menu-rendering strings share one translation context with the class below so :func:`value_label_for` — a free function, exported for a future renderer (phase-6&apos;s settings dialog) — is caught by the same ``tr()`` extraction pass as the class&apos;s own strings.</extracomment>
        <translation>毎回確認する</translation>
    </message>
    <message>
        <location filename="../ui/project_prefs_actions.py" line="75"/>
        <source>Always pick up the library change</source>
        <translation>常にライブラリの変更を取り込む</translation>
    </message>
    <message>
        <location filename="../ui/project_prefs_actions.py" line="78"/>
        <source>Always keep the referenced version</source>
        <translation>常に参照中のバージョンを維持する</translation>
    </message>
    <message>
        <location filename="../ui/project_prefs_actions.py" line="84"/>
        <source>Set to: %1</source>
        <translation>設定値: %1</translation>
    </message>
    <message>
        <location filename="../ui/project_prefs_actions.py" line="219"/>
        <source>Confirm before overwriting a cel</source>
        <extracomment>The provider the caller supplies: returns the active document, or ``None`` when no document is open.</extracomment>
        <translation>セルを上書きする前に確認する</translation>
    </message>
    <message>
        <location filename="../ui/project_prefs_actions.py" line="221"/>
        <source>When a referenced library asset changes</source>
        <translation>参照しているライブラリのアセットが変更されたとき</translation>
    </message>
    <message>
        <location filename="../ui/project_prefs_actions.py" line="227"/>
        <source>Confirm: %1</source>
        <translation>確認: %1</translation>
    </message>
    <message>
        <location filename="../ui/project_prefs_actions.py" line="230"/>
        <location filename="../ui/project_prefs_actions.py" line="231"/>
        <source>Project confirmations</source>
        <translation>プロジェクトの確認</translation>
    </message>
    <message>
        <location filename="../ui/project_prefs_actions.py" line="236"/>
        <source>Restore this confirmation so it asks again</source>
        <translation>この確認を元に戻して、再び確認するようにする</translation>
    </message>
</context>
<context>
    <name>_Tile_Pixel_Editor</name>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="113"/>
        <location filename="../ui/tileset_editor_panel.py" line="157"/>
        <source>Tile pixel editor</source>
        <extracomment>Thumbnail edge (px) for a tile swatch in the grid list (presentation-only, not a domain tuning value — cf. Palette_Panel&apos;s swatch size). On-screen pixel size of one tile pixel in the tile editor dialog.</extracomment>
        <translation>タイルピクセルエディター</translation>
    </message>
    <message>
        <location filename="../ui/tileset_editor_panel.py" line="115"/>
        <location filename="../ui/tileset_editor_panel.py" line="159"/>
        <source>Left-click to paint, right-click to erase</source>
        <translation>左クリックで描画、右クリックで消去</translation>
    </message>
</context>
<context>
    <name>_Track_Table_Model</name>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="241"/>
        <source>Frame %1</source>
        <extracomment>Longest edge (px) of a cached per-cell thumbnail. Mirrors ``timeline_panel._THUMBNAIL_EDGE`` exactly (visual consistency between the two cell surfaces the toggle swaps between); a presentation-only sizing literal, not a domain tuning value (Article II does not reach it, like its strip twin). Custom data roles carried on every cell, alongside the standard Qt roles.</extracomment>
        <translation>フレーム %1</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="258"/>
        <source>%1, %2</source>
        <translation>%1、%2</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="263"/>
        <source>%1, %2 — empty</source>
        <translation>%1、%2 — 空</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="270"/>
        <source>%1, track %2</source>
        <translation>%1、トラック %2</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="275"/>
        <source>%1, track %2, empty</source>
        <translation>%1、トラック %2、空</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="280"/>
        <source>Occupied cell</source>
        <translation>描画のあるセル</translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="280"/>
        <source>Empty cell</source>
        <translation>空のセル</translation>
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
            <numerusform>フレーム %1、%n ミリ秒</numerusform>
        </translation>
    </message>
    <message>
        <location filename="../ui/timeline_grid_view.py" line="343"/>
        <source>Track %1</source>
        <translation>トラック %1</translation>
    </message>
</context>
<context>
    <name>_WheelPad</name>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="309"/>
        <source>Colour wheel</source>
        <extracomment>Hue at the top of the circle, in degrees (achromatic fallback keeps this hue). Number of conical-gradient stops sweeping the hue circle (six primaries + wrap). Edge of a harmony/preview swatch button, px (presentation-only sizing). Minimum wheel diameter, px (presentation-only sizing). Marker radius drawn at the current hue/saturation, px. Keyboard nudge steps for the wheel (hue degrees / saturation fraction). Single left click — paint this swatch&apos;s colour, leave the wheel alone. Double left click / Space / Return — adopt this swatch&apos;s colour into the wheel, paint nothing. Emitted with ``(hue_degrees, saturation)`` when the user picks on the wheel.</extracomment>
        <translation>カラーホイール</translation>
    </message>
    <message>
        <location filename="../ui/colour_wheel_widget.py" line="312"/>
        <source>Hue and saturation wheel; use the arrow keys or the numeric fields to pick a colour without a mouse</source>
        <translation>色相と彩度のホイール (マウスを使わずに色を選ぶには、矢印キーまたは数値フィールドを使用)</translation>
    </message>
</context>
<context>
    <name>export</name>
    <message>
        <location filename="../ui/export_actions.py" line="98"/>
        <location filename="../ui/export_actions.py" line="109"/>
        <source>Export</source>
        <extracomment>The source document that was submitted for export (never the exported file&apos;s own bytes — REQ-P11-UI-014). The export settings as used for this run (JSON-scalar values only — bounded by ``logic.constants.MAX_METADATA_BYTES`` at ingress).</extracomment>
        <translation>エクスポート</translation>
    </message>
    <message>
        <location filename="../ui/export_actions.py" line="99"/>
        <source>Open a document before exporting.</source>
        <translation>エクスポートする前にドキュメントを開いてください。</translation>
    </message>
    <message>
        <location filename="../ui/export_actions.py" line="110"/>
        <source>Choose a destination path before exporting.</source>
        <translation>エクスポートする前に保存先のパスを選択してください。</translation>
    </message>
</context>
<context>
    <name>theme</name>
    <message>
        <location filename="../ui/theme.py" line="161"/>
        <source>unknown style: %1</source>
        <extracomment>%1 is the internal style name that could not be found.</extracomment>
        <translation>不明なスタイル: %1</translation>
    </message>
    <message>
        <location filename="../ui/theme.py" line="166"/>
        <source>unknown theme: %1</source>
        <translation>不明なテーマ: %1</translation>
    </message>
</context>
<context>
    <name>tilemap_io</name>
    <message>
        <location filename="../ui/tilemap_io_actions.py" line="44"/>
        <source>Export Tiled Map</source>
        <extracomment>Tiled JSON file filter (format identifier, not a translated string).</extracomment>
        <translation>Tiled マップをエクスポート</translation>
    </message>
    <message>
        <source>Export failed</source>
        <translation type="vanished">エクスポートに失敗しました</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_io_actions.py" line="55"/>
        <source>Export Failed</source>
        <translation>エクスポートに失敗しました</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_io_actions.py" line="57"/>
        <source>Could not export the map: %1</source>
        <translation>マップをエクスポートできませんでした: %1</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_io_actions.py" line="80"/>
        <source>Import Tiled Map</source>
        <translation>Tiled マップをインポート</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_io_actions.py" line="96"/>
        <source>Import Failed</source>
        <translation>インポートに失敗しました</translation>
    </message>
    <message>
        <source>Import failed</source>
        <translation type="vanished">インポートに失敗しました</translation>
    </message>
    <message>
        <location filename="../ui/tilemap_io_actions.py" line="98"/>
        <source>Could not import the map: %1</source>
        <translation>マップをインポートできませんでした: %1</translation>
    </message>
</context>
<context>
    <name>tool_icons</name>
    <message>
        <location filename="../ui/tool_icons.py" line="129"/>
        <source>unknown tool glyph id: %1</source>
        <extracomment>The importable package the glyph bundle is shipped inside (package data), matching ``data/guide_content.py``&apos;s ``BUNDLE_PACKAGE`` convention. Package-data subdirectory holding the eleven glyphs, relative to :data:`_ICON_PACKAGE` (``pixelart_creator/icons/tools/``). SVG file extension for a glyph resource. Square render size, in device-independent pixels, for the rasterised glyph and its tinted pixmap. One named constant, referenced everywhere a size is needed in this module (S12) — this module owns no other size. The theme role whose colour tints every glyph (`ui/theme.py`&apos;s role palette; `text` exists in both themes, QT-D1). The eleven shipped `tool_id`s, one per authored glyph stem (`pixelart_creator/icons/tools/&lt;id&gt;.svg`) — the exact `tool_id` class attributes carried by `ui/tools/*.py` (pencil, eraser, fill, line, picker, rectangle, ellipse, select_rect, select_lasso, select_wand, dither). Kept as a literal tuple here (not imported from each tool class) so this module has no dependency on the tool-strategy classes themselves — only on the glyph *ids* they happen to share.</extracomment>
        <translation>不明なツールグリフ ID: %1</translation>
    </message>
    <message>
        <location filename="../ui/tool_icons.py" line="136"/>
        <source>missing tool glyph asset for: %1</source>
        <translation>ツールグリフのアセットが見つかりません: %1</translation>
    </message>
    <message>
        <location filename="../ui/tool_icons.py" line="153"/>
        <source>unknown theme: %1</source>
        <translation>不明なテーマ: %1</translation>
    </message>
</context>
<context>
    <name>tools</name>
    <message>
        <location filename="../ui/tools/dither_tool.py" line="65"/>
        <source>Dither</source>
        <extracomment>The two dither modes accepted by ``logic.dither.make_dither_command``.</extracomment>
        <translation>ディザ</translation>
    </message>
    <message>
        <location filename="../ui/tools/ellipse_tool.py" line="29"/>
        <source>Ellipse</source>
        <translation>楕円</translation>
    </message>
    <message>
        <location filename="../ui/tools/eraser.py" line="25"/>
        <source>Eraser</source>
        <extracomment>Indexed buffers erase to palette index 0 (the buffer&apos;s own default value).</extracomment>
        <translation>消しゴム</translation>
    </message>
    <message>
        <location filename="../ui/tools/fill.py" line="23"/>
        <source>Fill</source>
        <translation>バケツ</translation>
    </message>
    <message>
        <location filename="../ui/tools/lasso_tool.py" line="30"/>
        <source>Lasso Select</source>
        <translation>投げ縄選択</translation>
    </message>
    <message>
        <location filename="../ui/tools/line.py" line="29"/>
        <source>Line</source>
        <translation>直線</translation>
    </message>
    <message>
        <location filename="../ui/tools/magic_wand_tool.py" line="36"/>
        <source>Magic Wand</source>
        <extracomment>A wand click always (re)selects; it never starts a floating move. Colour tolerance; default exact match (CL-1). Set by the shell control.</extracomment>
        <translation>自動選択</translation>
    </message>
    <message>
        <location filename="../ui/tools/pencil.py" line="49"/>
        <source>Pencil</source>
        <translation>鉛筆</translation>
    </message>
    <message>
        <location filename="../ui/tools/rect_select_tool.py" line="23"/>
        <source>Rectangle Select</source>
        <translation>矩形選択</translation>
    </message>
    <message>
        <location filename="../ui/tools/rectangle_tool.py" line="29"/>
        <source>Rectangle</source>
        <translation>長方形</translation>
    </message>
</context>
<context>
    <name>widget</name>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="62"/>
        <source>Loop</source>
        <translation>ループ</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="63"/>
        <source>Once</source>
        <translation>1 回</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="64"/>
        <source>Ping-Pong</source>
        <translation>往復</translation>
    </message>
    <message>
        <location filename="../ui/frame_tags_panel.py" line="65"/>
        <source>Reverse</source>
        <translation>逆再生</translation>
    </message>
</context>
</TS>
