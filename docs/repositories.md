# プロジェクト一覧

2026-12-29 に [TrainLCD](https://github.com/orgs/TrainLCD/repositories) の公開リポジトリを確認しました。既定ブランチは調査の入口です。実装時は対象の `AGENTS.md` と実際の開発ブランチを確認してください。

## 最新の一覧を取得する

GitHub CLI で認証後、次のコマンドを実行します。現在の権限で参照できる全ページを取得し、設計・起票・実装の候補を表示します。列は名前、公開範囲、既定ブランチ、Issue の有効状態、説明です。

```sh
gh api --paginate 'orgs/TrainLCD/repos?type=all&per_page=100' \
  --jq '.[] | select(.archived == false) | [.name, .visibility, .default_branch, .has_issues, .description] | @tsv'
```

- 新規・非公開プロジェクトも同じ手順で扱います。対象の README、運用ルール、呼び出し元や配布設定を権限のある環境で確認します。非公開の一覧やその内容を Startsida に保存しません。
- GitHub 連携を使う場合も、Org に絞り、結果を最後のページまで取得します。取得エラーや権限不足のときは、見えなかった範囲を明記します。
- アーカイブを含めて棚卸しするときは `select(.archived == false) |` を外し、列に `.archived` を加えます。公開一覧の更新時は `type=public` で照合します。

## 現行プロジェクト

| リポジトリ | 既定 | 何を調べるか | 検証の入口 |
| --- | --- | --- | --- |
| [MobileApp](https://github.com/TrainLCD/MobileApp) | dev | 乗車判定、経路案内、画面・音声、位置情報。まず [AGENTS.md](https://github.com/TrainLCD/MobileApp/blob/dev/AGENTS.md) と `src/` | `npm run lint`、`npm test`、`npm run typecheck` |
| [StationAPI](https://github.com/TrainLCD/StationAPI) | dev | 鉄道 CSV、バス GTFS、停車パターン、経路検索、GraphQL。[データと API](https://github.com/TrainLCD/StationAPI/blob/dev/docs/graphql-and-data.md) | `make test`、データは `cargo run -p data_validator`、スキーマは起動後に `make schema` |
| [Functions](https://github.com/TrainLCD/Functions) | dev | アプリ向け Worker。認証、音声合成、フィードバック、エージェント。`src/index.ts` から各処理へ | `npm run typecheck && npm run lint && npm test` |
| [Website](https://github.com/TrainLCD/Website) | dev | 公式サイト、障害情報、問い合わせフォーム。`apps/lp`、`apps/status`、`apps/questionnaire` | `npm run lint`、`apps/status` と `apps/questionnaire` で各 `npm test` |
| [TechNotes](https://github.com/TrainLCD/TechNotes) | main | [技術ブログ](https://tech.trainlcd.app/)の記事（`content/posts/`）、静的サイトの生成と[公開手順](architecture.md#技術ブログ) | `npm ci` 後に `npm test`、公開設定は `npm run deploy:check` |
| [THQ](https://github.com/TrainLCD/THQ) | main | 走行・操作ログ、履歴、集計。Rust サーバーと `worker/` | [CI の DB・Worker 比較手順](https://github.com/TrainLCD/THQ/blob/main/.github/workflows/test.yml)、`cargo test` |
| [Theia](https://github.com/TrainLCD/Theia) | master | THQ の観測画面。履歴とリアルタイム表示。`server/api/` と `src/` | `vp install` 後に `vp check`、`vp test` |
| [DecisionRAG](https://github.com/TrainLCD/DecisionRAG) | main | Issue・PR・文書の検索と根拠付き回答。`backend/`、`rust/`、`src/` | [CI](https://github.com/TrainLCD/DecisionRAG/blob/main/.github/workflows/ci.yml) の Rust・WASM・ブラウザテスト |
| [ReviewTriage](https://github.com/TrainLCD/ReviewTriage) | main | ストアレビューの調査、重複判定、起票。`src/analysis.rs`、`src/github.rs` | `cargo test --locked` |
| [feedback-autofix](https://github.com/TrainLCD/feedback-autofix) | dev | フィードバックから自動修正する共通 Action。`prepare/`、`report/` | `npm test`、利用側の参照 SHA |
| [Go](https://github.com/TrainLCD/Go) | main | 列車種別検索の Web アプリ。`graphql/queries.ts`、`hooks/useFetchRoutes.ts` | `npm run build`、検索結果の確認 |
| [TAB5Firmware](https://github.com/TrainLCD/TAB5Firmware) | master | M5Stack Tab5 で駅検索・LED 案内。`src/search_screen.cpp`、`src/led_screen.cpp` | [設定手順](https://github.com/TrainLCD/TAB5Firmware/blob/master/CLAUDE.md) と `pio run`。実機確認は別途 |
| [TrainLED](https://github.com/TrainLCD/TrainLED) | main | Web 版 LED 表示。`src/app/led/`、`src/hooks/`。Protobuf の生成元に注意 | `npm run lint`、`npm run build` |
| [AppClips](https://github.com/TrainLCD/AppClips) | main | App Clips の案内ページ。`src/app/page.tsx` | `npm run build`、案内文と QR の表示 |
| [route-agent](https://github.com/TrainLCD/route-agent) | main | 経路探索の実験。`src/mastra/agents/`、`src/mastra/tools/station-tool.ts` | `npm run build`。外部接続を伴う実験は設定を確認 |
| [DataManager](https://github.com/TrainLCD/DataManager) | main | データ管理用デスクトップアプリの雛形。`src/main.rs`、`Dioxus.toml` | `cargo check`、対象の画面確認 |
| [csv-autofixer](https://github.com/TrainLCD/csv-autofixer) | main | 駅名ローマ字の誤記検出・レビュー・修正。`detect_typos.py` など | サンプル CSV で差分を確認。外部 API の呼び出しに注意 |
| [discuss](https://github.com/TrainLCD/discuss) | main | 作品や利用例の共有 | README と投稿先の確認 |
| [Startsida](https://github.com/TrainLCD/Startsida) | main | 横断設計、プロジェクト一覧、調査・起票・実装スキル | [作業指針](../AGENTS.md) |

## アーカイブ一覧

次のリポジトリは履歴の参照用です。設計・起票・実装の対象から外します。移行先が明記されていないものは、現行コードの利用箇所から担当を調べます。

| 分野 | アーカイブ | 移行先・調査の手掛かり |
| --- | --- | --- |
| Web | [QuestionnaireForm](https://github.com/TrainLCD/QuestionnaireForm)、[Status](https://github.com/TrainLCD/Status) | Website の `apps/questionnaire`、`apps/status` |
| データ | [sqlgen](https://github.com/TrainLCD/sqlgen)、[Migration](https://github.com/TrainLCD/Migration)、[SAPIPref](https://github.com/TrainLCD/SAPIPref) | sqlgen から Migration を経たデータ管理は StationAPI を確認 |
| API | [BFF](https://github.com/TrainLCD/BFF)、[Thinner](https://github.com/TrainLCD/Thinner)、[gRPCProto](https://github.com/TrainLCD/gRPCProto) | 公開 GraphQL は StationAPI。旧形式を参照するクライアントでは依存バージョンを確認 |
| 観測 | [THQMe](https://github.com/TrainLCD/THQMe)、[ClassicTHQMe](https://github.com/TrainLCD/ClassicTHQMe) | THQMe の移行先は Theia |
| 経路・リンク | [RouteBuilder](https://github.com/TrainLCD/RouteBuilder)、[ClassicRouteBuilder](https://github.com/TrainLCD/ClassicRouteBuilder)、[Deep](https://github.com/TrainLCD/Deep) | 履歴のみ |
| サポート | [CSApp](https://github.com/TrainLCD/CSApp)、[CSMan](https://github.com/TrainLCD/CSMan)、[CSWebApp](https://github.com/TrainLCD/CSWebApp)、[CSWebUI](https://github.com/TrainLCD/CSWebUI) | 問い合わせの現行経路は [データの流れ](architecture.md) を参照 |
| その他 | [AntiqueWebApp](https://github.com/TrainLCD/AntiqueWebApp)、[DiscordSAPI](https://github.com/TrainLCD/DiscordSAPI)、[ImageGenerator](https://github.com/TrainLCD/ImageGenerator)、[M5PaperBLE](https://github.com/TrainLCD/M5PaperBLE) | 履歴のみ |
