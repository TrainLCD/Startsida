# Startsida

TrainLCD のプロジェクトを横断して、仕様を調べ、Issue を起票し、実装を始めるためのリポジトリです。設計の経緯やプロジェクト間の関係をここで共有し、コードはそれぞれのリポジトリで変更します。

**設計・起票・実装の前に、既存の構造と設計意図を調べます。** 要望に直接関係する箇所だけを読んで作り始めることは禁止です。[調査の完了条件](docs/workflow.md#調査の完了条件)は各スキルに共通です。

| やりたいこと | 最初に読むもの |
| --- | --- |
| どこに相談・起票するか決める | [プロジェクト一覧と移行先](docs/repositories.md) |
| 変更がどこまで届くか調べる | [データの流れと検証箇所](docs/architecture.md) |
| 複数のプロジェクトにまたがる変更を設計する | [設計メモと進め方](docs/workflow.md) |
| 原因・仕様・残件を調べる、設計案や検証結果を得る | [調査・設計スキル](.agents/skills/trainlcd-investigate/SKILL.md) |
| 既存 Issue を探す、下書きや起票を依頼する | [起票スキル](.agents/skills/trainlcd-issue/SKILL.md) |
| 機能追加や修正を依頼する | [実装・修正スキル](.agents/skills/trainlcd-implement/SKILL.md) |
| 共通の `AGENTS.md` 更新を各リポジトリに反映する | [同期スキル](.agents/skills/trainlcd-sync-agents/SKILL.md) ・ [スクリプトの使い方](docs/sync-agents.md) |

## Startsida から依頼する

このディレクトリを Codex で開きます。リポジトリ名が分からない場合は、使った画面や操作、期待する結果から説明できます。

調査・設計・検証だけの依頼でも、回答前に[既存 Issue の条件と作業順](docs/workflow.md#既存-issue-の条件と作業順)を確認します。Issue 番号の指定は不要です。該当する Issue と根拠を示して報告し、コードの変更や Issue・PR の作成は行いません。

```text
$trainlcd-investigate 乗車判定を Rust に一本化するうえで、残っている懸念はありますか？
```

```text
$trainlcd-investigate 駅の近くでバス路線が一覧に出ません。
API の検索結果とアプリの表示条件を調べて、修正が必要か教えてください。
```

```text
$trainlcd-investigate 乗車履歴で停車時間を確認したいです。
今ある計測値から分かる範囲と、追加の計測が必要な範囲を分けて設計してください。
```

Issue の下書きや起票を依頼する場合は、どこまで進めるか指定します。

```text
$trainlcd-issue 駅の近くでバス路線が一覧に出ないという報告です。
既存 Issue、API の検索結果、アプリの表示条件を調べて、起票案まで作ってください。
```

実装を依頼すると、番号の指定がなくても[既存 Issue の条件と作業順](docs/workflow.md#既存-issue-の条件と作業順)を調べ、編集前に今回の対応範囲と未達の条件をお知らせします。前提を満たす範囲で実装し、検証、コミット、push、PR 作成まで進みます。マージやデプロイは含みません。

```text
$trainlcd-implement TrainLCD/<リポジトリ名>#<番号> の完了条件に沿って実装してください。
```

新しい技術的な取り組みを実装した場合は、完了報告で仮題と読者に伝えたいポイントを添えて、[TechNotes](docs/architecture.md#技術ブログ) への記事化を提案します。記事の執筆には別途依頼が必要です。

TechNotes の初稿・修正版をお渡しする前に、[執筆と推敲の手順](.agents/skills/trainlcd-implement/SKILL.md#technotes-の執筆と推敲)に沿って原稿全体を読み直します。一か所でも指摘があれば、ほかの節や図表にある同様の問題もまとめて直します。

**[TechNotes の記事追加](.agents/skills/trainlcd-implement/SKILL.md#technotes-の記事追加時の例外)は例外です。** 次のように PR 作成まで依頼しても、ローカルで原稿を作成・検証し、ファイルパスと検証結果をお知らせしたところで止まります。原稿を確認し、「この内容で PR を作成してください」と伝えると、push と PR 作成に進みます。

```text
$trainlcd-implement 今回の実装について TechNotes に記事を追加し、PR を作成してください。
```

```text
$trainlcd-sync-agents Startsida の AGENTS.md の共通部分を更新しました。
Org 全体の差分を確認し、レビューした変更を各リポジトリに PR で提出してください。
```

## 手元で作業する

調査には GitHub 上のソースも使えます。編集する場合は既存の作業ディレクトリを確認し、手元にない対象だけを取得します。次は GitHub CLI で2件を取得する例です。

```sh
mkdir -p repos
gh repo clone TrainLCD/StationAPI repos/StationAPI
gh repo clone TrainLCD/MobileApp repos/MobileApp
git -C repos/StationAPI status --short --branch
git -C repos/MobileApp status --short --branch
```

`repos/` 以下は独立した Git リポジトリです。Startsida の `git status` には変更が出ません。ブランチの作成、テスト、差分確認は各リポジトリで行います。環境設定は各 README と `AGENTS.md` を参照してください。

Startsida は公開されています。非公開プロジェクトは[権限に応じた一覧](docs/repositories.md#最新の一覧を取得する)から調べます。手元の作業メモには Git の追跡対象外の `.local/` を使えます。認証情報や利用者の生データはメモにも残さないでください。

## ライセンス

Startsida は [MIT ライセンス](LICENSE) で公開しています。
