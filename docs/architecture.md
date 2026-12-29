# データの流れと検証箇所

症状を確認した場所から、値を決めている場所までさかのぼります。次に、同じ値を受け取るほかの画面・サービスも調べます。図は主要な経路を抜粋したものです。[プロジェクト一覧](repositories.md)から各実装を開けます。

```mermaid
flowchart LR
  Data[鉄道 CSV・バス GTFS] --> S[StationAPI]
  S -->|GraphQL の検索結果| M[MobileApp]
  S -->|駅・路線| T[TAB5Firmware]
  M -->|認証・音声・報告| F[Functions]
  W[Website のフォーム] -->|報告| F
  M -->|計測イベント| H[THQ]
  H -->|履歴・リアルタイム通知| V[Theia]
  F -->|フィードバックの振り分け| I[GitHub Issues]
  R[ReviewTriage] -->|ストアレビューから起票| I
  I --> D[DecisionRAG]
```

## 駅・バス停・列車種別

1. StationAPI の [鉄道データ](https://github.com/TrainLCD/StationAPI/blob/dev/data/README.md)と [GTFS 登録情報](https://github.com/TrainLCD/StationAPI/blob/dev/data/gtfs-feeds/README.md)を確認します。`preprocessor/` が生成するデータと、手で編集する入力を区別します。同じ駅グループでも路線ごとに駅 ID が異なる場合があります。
2. [StationAPI の構成](https://github.com/TrainLCD/StationAPI/blob/dev/AGENTS.md)に沿い、`build.rs`、`src/index.rs`、`src/repository.rs`、`stationapi/src/use_case/`、`src/graphql/` を追います。生成済みデータの有無でビルド時の入力が変わるため、検証に使った入力を記録します。
3. [公開スキーマ](https://github.com/TrainLCD/StationAPI/blob/dev/schema/public.graphql)と、利用側が実際に取得するフィールドを照合します。MobileApp は [クエリ定義](https://github.com/TrainLCD/MobileApp/blob/dev/src/lib/graphql/queries.ts)と [通信・キャッシュ](https://github.com/TrainLCD/MobileApp/blob/dev/src/lib/gql.ts)からフック、状態、画面まで追います。共有フィールドを変える場合は Go、TAB5Firmware、route-agent でも操作名やフィールド名を検索します。

### 周辺のバス路線が表示されないとき

[近傍バス停の仕様](https://github.com/TrainLCD/StationAPI/blob/dev/docs/nearby-bus-stops.md)と [リゾルバー](https://github.com/TrainLCD/StationAPI/blob/dev/src/graphql/query.rs)を確認します。MobileApp の `GetNearbyBusStops` は `nearbyBusStops` から `line` を取得します。[useNearbyBusLines](https://github.com/TrainLCD/MobileApp/blob/dev/src/hooks/useNearbyBusLines.ts) では同じ路線 ID の最初の候補を残し、[路線選択画面](https://github.com/TrainLCD/MobileApp/blob/dev/src/screens/SelectLineScreen.tsx)で表示に使います。

| 確認結果 | 次の調査先 | 検証例 |
| --- | --- | --- |
| 期待する停留所がデータにない | StationAPI の登録元、適用日、正規化、生成結果 | 対象路線と隣接する停留所の ID・順序を照合 |
| 同じ座標を渡しても候補から漏れる | StationAPI の距離条件、停留所グループ、候補の並び | 範囲の内外、同じ乗り場に複数路線がある場合を比較 |
| 応答にはあるが画面に出ない | MobileApp の検索座標、キャッシュキー、路線 ID による集約、画面の絞り込み | [フックのテスト](https://github.com/TrainLCD/MobileApp/blob/dev/src/hooks/useNearbyBusLines.test.ts) と画面で、再訪時・座標なし・同一路線の複数候補を確認 |

この切り分けで API の応答が正しく、表示条件にだけ原因があれば、StationAPI は検証先に留めます。路線は表示されるのに選択できない場合は、[StationAPI #1897](https://github.com/TrainLCD/StationAPI/issues/1897) のように、路線に対応する停留所の情報が欠けていないかも調べます。

導入時の [StationAPI PR #1911](https://github.com/TrainLCD/StationAPI/pull/1911) と [MobileApp PR #7464](https://github.com/TrainLCD/MobileApp/pull/7464) には、API を先に反映する理由と両側の検証内容が残っています。アプリでは画面の一覧と[停車駅キャッシュ](https://github.com/TrainLCD/MobileApp/blob/dev/src/hooks/useStationsCache.ts)の両方が周辺路線を利用します。

## アプリ向け API と音声

MobileApp の [音声リクエスト](https://github.com/TrainLCD/MobileApp/blob/dev/src/utils/ttsSpeechFetcher.ts)と Functions の [POST /tts](https://github.com/TrainLCD/Functions/blob/dev/src/routes/tts.ts) を対にして読みます。セッション、言語、読み上げ速度、返却 ID、音声形式を照合します。音声が古い場合は端末の再利用条件と、[Worker のキャッシュ](https://github.com/TrainLCD/Functions/blob/dev/AGENTS.md)のキー・言語別の保存内容をそれぞれ調べます。

速度を増やす場合は両側の許可値、旧クライアントの既定値、異なる速度のキャッシュが混ざらないことを検証します。合成サービスはテストで置き換え、キャッシュ命中・未命中・取得失敗を分けます。

## 乗車判定・計測・観測画面

- **送信**　MobileApp の [useTelemetrySender](https://github.com/TrainLCD/MobileApp/blob/dev/src/hooks/useTelemetrySender.ts) で送信条件、計測時刻、単位、欠損時の表現を確認します。たとえば位置情報の速度は m/s から km/h に変換され、負の値や欠損は `null` になります。
- **受信・保存・集計**　THQ の [GraphQL](https://github.com/TrainLCD/THQ/blob/main/src/graphql.rs) と [Worker](https://github.com/TrainLCD/THQ/tree/main/worker) で入力型、保存、履歴取得、集計を追います。計測時刻と受信時刻を分け、旧端末から値が来ない場合も比較します。
- **表示**　Theia の [履歴取得](https://github.com/TrainLCD/Theia/blob/master/server/api/thq-ride-history.get.ts) と [リアルタイム購読](https://github.com/TrainLCD/Theia/blob/master/src/useThqSocket.ts) は別々に確認します。再接続や履歴の再読込でも同じ単位と時系列になるかを調べます。

実走行の調査では [THQ の調査手順](https://github.com/TrainLCD/THQ/blob/main/AGENTS.md) に従います。観測履歴から分かることと、端末が実際に表示した内容を区別します。公開の再現テストには合成データを使います。

## 問い合わせ・自動修正・検索

- アプリの [useFeedback](https://github.com/TrainLCD/MobileApp/blob/dev/src/hooks/useFeedback.ts) と Website の [フォーム用 Worker](https://github.com/TrainLCD/Website/blob/dev/apps/questionnaire/worker.js) から Functions の [受付処理](https://github.com/TrainLCD/Functions/blob/dev/src/routes/feedback.ts) に報告が届きます。Web では `/api/feedback` から認証を経て `/postFeedback` に転送します。受付成功後はキューと[振り分け処理](https://github.com/TrainLCD/Functions/blob/dev/src/consumers/feedbackTriage.ts)を確認します。
- 自動修正では [Functions](https://github.com/TrainLCD/Functions/blob/dev/.github/workflows/auto_fix_from_feedback.yml) と [StationAPI](https://github.com/TrainLCD/StationAPI/blob/dev/.github/workflows/auto_fix_from_feedback.yml) の `uses` が指す feedback-autofix の SHA を確認します。[MobileApp](https://github.com/TrainLCD/MobileApp/blob/dev/.github/workflows/auto_fix_from_feedback.yml) では独自のスクリプトも確認します。匿名化、重複防止、失敗時の報告を、実際に投稿せずにテストします。
- [ReviewTriage](https://github.com/TrainLCD/ReviewTriage) はストアレビューを起点に調査・起票します。フォームの経路とは独立しています。同じ症状で既に Issue がないかを検索します。
- [DecisionRAG](https://github.com/TrainLCD/DecisionRAG/blob/main/AGENTS.md) で過去の判断を探した場合は、引用先の Issue・PR・コードで確かめます。公開検索と認証が必要な検索の境界を保ちます。

## 技術ブログ

[TechNotes の記事](https://github.com/TrainLCD/TechNotes/tree/main/content/posts)は Markdown で管理します。[ビルド処理](https://github.com/TrainLCD/TechNotes/blob/main/scripts/build.js)が記事の先頭にある YAML を検証し、一覧と記事ページを `dist/` に生成します。記事の追加を依頼されたら、[執筆手順](https://github.com/TrainLCD/TechNotes/blob/main/README.md#記事を追加する)に沿って作成し、`npm test` で検索、タグ、記事表示、オフラインでの再読を確認します。

Startsida から記事を追加するときは、[記事追加時の例外](../.agents/skills/trainlcd-implement/SKILL.md#technotes-の記事追加時の例外)に従い、人間が原稿を確認して PR 作成を明示的に依頼するまで、push と PR の作成・更新を保留します。

[公開ワークフロー](https://github.com/TrainLCD/TechNotes/blob/main/.github/workflows/deploy.yml)は `main` 宛ての PR でテストとデプロイのドライランを行います。`main` への push 後は、検証に成功し、そのコミットが引き続きブランチの先頭なら [tech.trainlcd.app](https://tech.trainlcd.app/) に公開します。**未来日を指定した記事も公開対象です。** 下書きのまま `main` にマージしないでください。

## 公開コードと非公開プロジェクトの境界

[権限に応じた一覧](repositories.md#最新の一覧を取得する)で担当先を確認します。非公開側で検証が必要な場合は、その手順と結果を同じ公開範囲で管理します。

| 作業 | 公開コードから確認できること | 検証の境界 |
| --- | --- | --- |
| フォントの変更 | [MobileApp のセットアップ](https://github.com/TrainLCD/MobileApp/blob/dev/README.md)と `.gitmodules` で iOS・Android の参照先を確認 | システムフォントでの動作と、権限のある環境での実書体の表示を分けます。フォント本体は再配布しません |
| 署名・配布 | [iOS ビルド](https://github.com/TrainLCD/MobileApp/blob/dev/.github/workflows/build_ios_production.yml)で署名に使う入力と参照箇所を確認 | 署名資産の管理先は現行の CI と照合します。設定の調査中に証明書の更新や配布を実行しません |
| 問い合わせの管理 | [自動修正の手順](https://github.com/TrainLCD/MobileApp/blob/dev/docs/auto-fix-from-feedback.md)で管理チケットから修正先への連携を確認 | 原文はアクセスできる管理先で調べます。公開する再現手順には個人情報や添付画像の URL を含めません |
