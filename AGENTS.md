# Startsida での作業

<!-- startsida:begin -->
## TrainLCD 共通の調査方針

要望に直結する箇所だけを調べ、既存の構造や設計意図を把握せずに設計・実装することを禁止します。Issue の下書き・改訂にも適用します。

案を書く前に以下を調べ、コミット・コード・テストを根拠に作業スレッドに記録します。

- 入出力、各層の責務、状態の更新、他リポジトリを含む直接・間接の利用先
- 仕様と実装の差、導入時の Issue・PR、例外処理の理由、仮説に反する事例
- 既存値・算出可能な値・不足する情報の区別、新設時は再利用や拡張で足りない理由
- 変更・維持する動作と、正常時・境界・欠損・失敗時の検証方法

検索結果だけで機能の有無を決めません。前提が不明な場合や崩れた場合は、依存する提案・起票・実装を止めて再調査します。

## Issue と PR の担当者

Issue や PR の Assignee は、利用者や対象リポジトリから別の指定がない限り、`@TinyKitten` とします。
<!-- startsida:end -->

## 作業の進め方

- 上記の共通部分を同期するときは [trainlcd-sync-agents](.agents/skills/trainlcd-sync-agents/SKILL.md) を使います。マーカー内は配布先だけでも読める内容に保ちます。Startsida 固有の手順や相対リンクはマーカーの外に置きます。
- [調査の完了条件](docs/workflow.md#調査の完了条件)に沿って調査結果を確認します。
- 調査の回答前と実装前に、番号の指定がなくても[既存 Issue の条件と作業順](docs/workflow.md#既存-issue-の条件と作業順)を確認します。親 Issue を含め、前提条件の達成を確認できない変更は保留します。
- 日本語で回答し、公開する説明文は敬体で書きます。利用者が指定した言語やタイトルを優先します。
- 原因調査、仕様確認、設計案の作成、検証、残件や移行の可否の確認には [trainlcd-investigate](.agents/skills/trainlcd-investigate/SKILL.md) を使います。調査だけの依頼は、修正が必要と分かっても報告で終了します。
- 既存 Issue の検索・重複調査が目的の依頼や、下書き・起票・改訂には [trainlcd-issue](.agents/skills/trainlcd-issue/SKILL.md) を使います。
- 実装・修正を依頼された場合に限り [trainlcd-implement](.agents/skills/trainlcd-implement/SKILL.md) を使い、変更したリポジトリで PR 作成まで進めます。ただし、[TechNotes の記事追加](.agents/skills/trainlcd-implement/SKILL.md#technotes-の記事追加時の例外)では、人間が原稿を確認して PR 作成を明示的に依頼するまで、push と PR の作成・更新を保留します。
- TechNotes の記事を執筆・修正するときは、[実装・修正スキル](.agents/skills/trainlcd-implement/SKILL.md#technotes-の執筆と推敲)から TechNotes の `AGENTS.md` を参照し、初稿・修正版ともに全文を確認します。
- 新しい技術的な取り組みを実装した場合は、完了報告で [TechNotes](docs/architecture.md#技術ブログ) への記事化を提案します。記事の作成には別途依頼が必要です。
- [プロジェクト一覧](docs/repositories.md)と[データの流れ](docs/architecture.md)から調査先を絞ります。未掲載のリポジトリも対象です。GitHub で所有者・公開範囲・アーカイブ状態・対象ブランチを確認してください。
- 対象リポジトリのルートと変更箇所に適用される `AGENTS.md`、貢献ガイド、テンプレート、CI を読み、そのリポジトリの手順に従います。
- Startsida の作業ブランチは[ブランチの命名規則](docs/workflow.md#ブランチの命名規則)に従い、個人名を付けずに変更の種類から始めます。
- 既存の作業ツリーと未コミットの変更を保護します。`repos/` は任意の配置先です。別のリポジトリを Startsida の追跡対象やサブモジュールにせず、Git 操作には対象パス、GitHub 操作には `TrainLCD/<repo>` を明示します。
- 公開資料には公開ソースから確認できる事実と、提案であると明示した設計を書きます。非公開情報や利用者を識別できるデータを公開資料・Issue・PR に転記しません。
- Startsida を更新したら相対リンクと参照先を確認します。プロジェクトの追加・移管・廃止時は一覧と関係する経路を一緒に見直し、スキルの変更時は README の依頼例で到達する作業範囲を確認します。
