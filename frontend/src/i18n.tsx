import { createContext, useContext } from 'react'
import type { ReactNode } from 'react'
export type Locale='zh-CN'|'en'|'ja'
const translations:Record<string,[string,string]>={
  "隐私保护": ["Privacy protection","プライバシー保護"],
  "切到后台时锁定工作区": ["Lock workspace in background","バックグラウンドで作業領域をロック"],
  "锁定会退出当前页面并要求重新登录；未保存的修改会丢失。": ["Locking signs out this page and requires sign-in again. Unsaved changes will be lost.","ロックするとこのページからログアウトし、再ログインが必要です。未保存の変更は失われます。"],
  "锁定工作区": ["Lock workspace","作業領域をロック"],
  "本页已锁定，但未确认服务器会话已撤销。重新连接后请登录，并检查会话状态。": ["This page is locked, but server session revocation was not confirmed. Reconnect, sign in and check session status.","このページはロックされましたが、サーバーセッションの無効化は未確認です。再接続後にログインし、セッションの状態を確認してください。"],
  "观看日记": ["Viewing diary","視聴日記"],
  "观看次数": ["Viewing count","視聴回数"],
  "最近观看日期": ["Last viewing date","最終視聴日"],
  "观看日期": ["Viewing date","視聴日"],
  "添加观看记录": ["Add viewing entry","視聴記録を追加"],
  "删除这条观看记录？": ["Delete this viewing entry?","この視聴記録を削除しますか？"],
  "个人记录已保存": ["Personal record saved","個人記録を保存しました"],
  "收起筛选": ["Hide filters","絞り込みを閉じる"],
  "高级筛选": ["Advanced filters","詳細条件"],

  "定时自动更新": ["Scheduled updates","定期自動更新"],
  "刷新状态": ["Refresh status","状態を更新"],
  "固定时间间隔，从保存或上次调度起计算；不是每天指定时刻。定时任务仅支持全量样本及增量模式。首次启用将在一个间隔后运行。": ["Fixed intervals from save or last dispatch, not a specific time of day. Supports full sample and incremental modes. The first run starts after one interval.","保存時または前回の起動時からの固定間隔です。毎日の時刻指定ではありません。全量サンプルと差分モードに対応し、初回は1間隔後に実行します。"],
  "启用定时更新": ["Enable scheduled updates","定期更新を有効化"],
  "执行间隔（秒，60–604800）": ["Interval (seconds, 60–604800)","実行間隔（秒、60–604800）"],
  "启用计划前，请保存并启用支持全量或增量的来源。": ["Save and enable a full or incremental source before enabling its schedule.","スケジュールを有効化する前に全量または差分対応の収集元を保存・有効化してください。"],
  "保存定时配置": ["Save schedule","スケジュールを保存"],
  "当前计划": ["Current schedule","現在のスケジュール"],
  "下次调度": ["Next dispatch","次回起動"],
  "最近调度": ["Last dispatch","前回起動"],
  "每小时": ["Hourly","毎時"],
  "每天": ["Daily","毎日"],
  "每周": ["Weekly","毎週"],
  "计划已保存": ["Schedule saved","スケジュールを保存しました"],
  "已启用": ["Enabled","有効"],
  "已停用": ["Disabled","無効"],
  "已入队": ["Queued","待機列に追加済み"],
  "已有活动任务，跳过": ["Skipped: active task exists","実行中のタスクがあるためスキップ"],
  "来源不可用": ["Source unavailable","収集元を利用できません"],
  "排队中": ["Queued","待機中"],
  "执行中": ["Running","実行中"],
  "已完成": ["Completed","完了"],
  "失败": ["Failed","失敗"],
  "已取消": ["Canceled","キャンセル済み"],
  "定时触发": ["Scheduled","定期実行"],
  "手动触发": ["Manual","手動実行"],
  "收起": ["Collapse","折りたたむ"],
  "详情": ["Details","詳細"],
  "领取": ["Claimed","取得済み"],
  "恢复领取": ["Reclaimed","再取得済み"],
  "等待间隔": ["Waiting for interval","実行間隔待ち"],
  "等待重试": ["Waiting for retry","再試行待ち"],
  "成功": ["Succeeded","成功"],
  "已连接": ["Connected","接続済み"],
  "异常": ["Unavailable","異常"],
  "近期有心跳": ["Recent heartbeat","最近のハートビートあり"],
  "心跳超时": ["Heartbeat overdue","ハートビート期限切れ"],
  "暂无记录": ["No record","記録なし"],
  "登录成功": ["Sign-in succeeded","ログイン成功"],
  "登录失败": ["Sign-in failed","ログイン失敗"],
  "退出登录": ["Signed out","ログアウト"],
  "本机 HTTP 模式": ["Local HTTP mode","ローカルHTTPモード"],
  "已配置": ["Configured","設定済み"],
  "未配置": ["Not configured","未設定"],
  "离线独立容器 / 在线可信进程": ["Isolated offline container / trusted online process","独立オフラインコンテナ／信頼済みオンラインプロセス"],
  "可信进程执行，非安全沙箱": ["Trusted process, not a security sandbox","信頼済みプロセス（セキュリティサンドボックスではない）"],
  "无": ["None","なし"],
  "未报告": ["Not reported","未報告"],
  "未知": ["Unknown","不明"],
  "相关性": ["Relevance","関連度"],
  "发行日期（新到旧）": ["Release date (newest first)","発売日（新しい順）"],
  "发行日期（旧到新）": ["Release date (oldest first)","発売日（古い順）"],
  "标题": ["Title","タイトル"],
  "最近更新": ["Recently updated","最近更新"],
  "最近收录": ["Recently added","最近追加"],
  "稳定编号顺序": ["Stable ID order","固定ID順"],
  "时长": ["Duration","時間"],
  "编辑名称": ["Edit name","名前を編集"],
  "新增名称": ["New name","名前を追加"],
  "资料库": ["Library","ライブラリ"],
  "归档": ["Archive","アーカイブ"],
  "恢复": ["Restore","復元"],
  "任务已取消": ["Task canceled","タスクをキャンセルしました"],
  "取消此任务？不会关闭定时计划。": ["Cancel this task? The schedule will remain enabled.","このタスクをキャンセルしますか？スケジュールは無効になりません。"],
  "使用当前来源配置重新提交任务？": ["Resubmit with the current source configuration?","現在の収集元設定で再登録しますか？"],
  "撤销全部登录会话？包括当前设备，需要重新登录。": ["Revoke all sessions including this device? You will need to sign in again.","この端末を含む全セッションを無効にしますか？再ログインが必要になります。"],
  "语言覆盖主要业务页面；部分动态提示和来源内容保留原文。": ["Main business pages are translated; some dynamic messages and source content remain unchanged.","主要業務画面を翻訳しています。一部の動的メッセージと資料内容は原文のままです。"],
  "输出 {produced} · 新增 {created} · 更新 {updated} · 新冲突 {conflicts} · 跳过 {skipped} · 领取次数 {attempts}": ["Output {produced} · Created {created} · Updated {updated} · Conflicts {conflicts} · Skipped {skipped} · Attempts {attempts}","出力 {produced}・追加 {created}・更新 {updated}・競合 {conflicts}・スキップ {skipped}・試行 {attempts}"],
  "第 {attempt} 次": ["Attempt {attempt}","試行 {attempt}"],
  "来源最小间隔：{n} 秒。已有活动任务时跳过本次调度。关闭计划不撤销已经入队的任务；停用来源会阻止其后续执行。": ["Minimum interval: {n}s. Active tasks cause a dispatch to be skipped. Disabling a schedule does not cancel queued tasks; disabling the source prevents later execution.","最小間隔：{n}秒。活動中のタスクがあれば起動をスキップします。スケジュール停止では登録済みタスクはキャンセルされず、収集元の停止で後続実行が阻止されます。"],
  "提交": ["Submitted","登録"],
  "最早运行": ["Earliest run","最短実行時刻"],
  "关联筛选": ["Related filter","関連条件"],
  "未观看": ["Not watched","未視聴"],
  "想看": ["Want to watch","視聴予定"],
  "观看中": ["Watching","視聴中"],
  "已观看": ["Watched","視聴済み"],
  "已放弃": ["Dropped","中止"],
  "缺失": ["Missing","未入力"],
  "已锁定": ["Locked","ロック済み"],
  "解锁": ["Unlock","ロック解除"],
  "锁定": ["Lock","ロック"],
  "主内容": ["Main content","メインコンテンツ"],

  "清除": ["Clear","クリア"],
  "编辑": ["Edit","編集"],
  "发行日期": ["Release date","発売日"],
  "时长（分钟）": ["Duration (minutes)","時間（分）"],
  "说明": ["Description","説明"],
  "分类": ["Categories","分類"],
  "来源记录": ["Source reference","出典情報"],
  "选择已有资料": ["Select existing entry","既存資料を選択"],
  "关联": ["Link","関連付け"],
  "每次显示前 100 条，可搜索缩小范围。请先在字典页创建所需资料。": ["Up to 100 entries. Search to narrow results; create entries in the catalog first.","最大100件表示。検索で絞り込み、必要な資料は先にカタログで作成してください。"],
  "命名空间": ["Namespace","名前空間"],
  "编号": ["Identifier","識別番号"],
  "作品名称": ["Title","作品名"],
  "保存": ["Save","保存"],
  "取消": ["Cancel","キャンセル"],
  "新增作品": ["New work","作品を追加"],
  "搜索字典": ["Search catalog","カタログを検索"],
  "移除关联": ["Unlink","関連を解除"],
  "不限": ["Any","指定なし"],
  "最多显示 100 条；搜索可缩小范围。": ["Up to 100 results; refine by searching.","最大100件。検索で絞り込めます。"],
  "发行日历": ["Release calendar","発売カレンダー"],
  "月份": ["Month","月"],
  "只显示数据库中已有发行日期的未归档资料，点击日期应用筛选。": ["Shows dated, active records. Select a date to filter.","発売日が登録済みの未アーカイブ資料を表示。日付を選択して絞り込みます。"],
  "搜索": ["Search","検索"],
  "搜索建议": ["Suggestions","検索候補"],
  "排序": ["Sort","並び替え"],
  "含归档": ["Include archived","アーカイブを含む"],
  "重置": ["Reset","リセット"],
  "搜索模式": ["Search mode","検索モード"],
  "子串搜索（适合中日文）": ["Substring (Chinese/Japanese)","部分一致（中国語・日本語向け）"],
  "全文词项搜索": ["Full-text terms","全文検索"],
  "模糊搜索（PostgreSQL）": ["Fuzzy search (PostgreSQL)","あいまい検索（PostgreSQL）"],
  "命名空间（精确）": ["Namespace (exact)","名前空間（完全一致）"],
  "编号（精确）": ["Identifier (exact)","識別番号（完全一致）"],
  "发行日期起": ["Released from","発売日（開始）"],
  "发行日期止": ["Released through","発売日（終了）"],
  "最短时长": ["Minimum duration","最短時間"],
  "最长时长": ["Maximum duration","最長時間"],
  "缺失字段": ["Missing fields","未入力項目"],
  "应用组合筛选": ["Apply filters","絞り込みを適用"],
  "本机筛选收藏与搜索历史": ["Local saved filters and history","端末内の保存済み条件と履歴"],
  "仅存当前浏览器，不同步；同一设备使用者可能看到这些内容。历史默认不记录。": ["Stored in this browser only, not synced. Other device users may see it. History is off by default.","このブラウザ内にのみ保存され、同期されません。同じ端末の利用者が閲覧できる場合があります。履歴は初期状態で無効です。"],
  "记录本次会话后续搜索": ["Record searches for this session","このセッションの検索を記録"],
  "保存当前条件": ["Save current filters","現在の条件を保存"],
  "删除": ["Delete","削除"],
  "清除历史": ["Clear history","履歴を消去"],
  "清除筛选收藏": ["Clear saved filters","保存済み条件を消去"],
  "查找字典": ["Find catalog entry","カタログを探す"],
  "搜索作品": ["Search works","作品を検索"],
  "名称、编号、人员、标签或说明": ["Title, identifier, people, tags or description","名称・番号・人物・タグ・説明"],
  "筛选名称": ["Filter name","条件名"],
  "关闭别名编辑": ["Close alias editor","別名編集を閉じる"],
  "别名": ["Alias","別名"],
  "关联作品": ["Related works","関連作品"],
  "维护独立字典，并查看关联作品。": ["Manage catalog entries and related works.","カタログと関連作品を管理します。"],
  "资料名称": ["Entry name","資料名"],
  "搜索名称": ["Search names","名前を検索"],
  "导出个人资料": ["Export personal data","個人資料をエクスポート"],
  "平均评分": ["Average rating","平均評価"],
  "观看状态": ["Viewing status","視聴状況"],
  "全部": ["All","すべて"],
  "私人笔记": ["Private notes","非公開メモ"],
  "名称": ["Name","名前"],
  "取消编辑": ["Cancel editing","編集をキャンセル"],
  "浏览": ["Browse","閲覧"],
  "返回收藏夹": ["Back to collections","コレクションに戻る"],
  "移出收藏夹": ["Remove from collection","コレクションから削除"],
  "关注类型": ["Follow type","フォロー対象"],
  "刷新关注与统计": ["Refresh follows and statistics","フォローと統計を更新"],
  "发现并关注已有字典": ["Find and follow catalog entries","カタログからフォロー対象を探す"],
  "仅记录主动保存、收藏夹、关注操作等变更，不记录浏览行为或笔记内容。": ["Records explicit changes such as saves, collections and follows; not browsing or note contents.","保存・コレクション・フォローなどの明示的な変更のみ記録し、閲覧やメモの内容は記録しません。"],
  "收藏、私人笔记、评分、观看状态及关注均与来源资料独立。": ["Favorites, notes, ratings, viewing status and follows are independent of source metadata.","お気に入り・メモ・評価・視聴状況・フォローは情報源の資料から独立しています。"],
  "个人空间导航": ["Personal navigation","マイスペースのナビゲーション"],
  "搜索关注对象": ["Find follows","フォロー対象を検索"],
  "独立保存，不会被资料同步或合并覆盖。": ["Stored separately; sync and merge do not overwrite it.","独立して保存され、同期や統合で上書きされません。"],
  "编辑个人记录": ["Edit personal record","個人記録を編集"],
  "个人评分": ["Personal rating","個人評価"],
  "未评分": ["Not rated","未評価"],
  "个人标签（与公共分类分开）": ["Personal tags (separate from catalog tags)","個人タグ（共通分類とは別）"],
  "添加": ["Add","追加"],
  "保存个人记录": ["Save personal record","個人記録を保存"],
  "重新读取": ["Reload","再読み込み"],
  "加入收藏夹": ["Add to collection","コレクションに追加"],
  "可在个人空间创建收藏夹。": ["Create collections in your personal space.","マイスペースでコレクションを作成できます。"],
  "新增个人标签": ["New personal tag","個人タグを追加"],
  "别名与多语言名称": ["Aliases and multilingual names","別名と多言語名称"],
  "保留原始名称；独立管理搜索别名，不随采集覆盖。": ["Keep the original name; aliases are independent of collection updates.","元の名前を保持し、検索用の別名を収集更新とは独立して管理します。"],
  "移除": ["Remove","削除"],
  "未指定": ["Unspecified","未指定"],
  "保存别名": ["Save aliases","別名を保存"],
  "取消修改": ["Discard changes","変更を取り消す"],
  "私人封面": ["Private cover","非公開カバー"],
  "仅导入有权使用的非露骨 JPEG/PNG 图片。服务器会缩小并重新编码，移除原始文件元数据。": ["Import only authorized non-explicit JPEG/PNG images. The server resizes and re-encodes them, removing original metadata.","利用権限のある非露骨なJPEG/PNG画像のみ取り込めます。サーバーで縮小・再エンコードし、元のメタデータを除去します。"],
  "移除封面": ["Remove cover","カバーを削除"],
  "选择文件": ["Choose file","ファイルを選択"],
  "授权说明": ["Authorization note","利用許可の説明"],
  "保存封面": ["Save cover","カバーを保存"],
  "别名语言": ["Alias language","別名の言語"],
  "导入": ["Import","インポート"],
  "格式": ["Format","形式"],
  "最多 500 条；JSON 使用 works 数组；CSV 至少包含 namespace、identifier、title。": ["Up to 500 records. JSON uses a works array; CSV requires namespace, identifier and title.","最大500件。JSONはworks配列、CSVはnamespace、identifier、titleが必須です。"],
  "导入资料": ["Import records","資料をインポート"],
  "导出": ["Export","エクスポート"],
  "每次最多 500 条未归档作品，关联 UUID 仅适用于同一数据库，不是完整备份。": ["Up to 500 active works per export. Reference UUIDs apply only to the same database; this is not a full backup.","1回最大500件の未アーカイブ作品。関連UUIDは同一データベース内のみ有効で、完全バックアップではありません。"],
  "起始偏移量": ["Offset","開始オフセット"],
  "仅导入有权使用的资料；重复编号跳过，不覆盖已有数据。": ["Import only authorized data. Duplicate identifiers are skipped, not overwritten.","利用権限のある資料のみ取り込みます。重複番号はスキップし、既存データを上書きしません。"],
  "安装与更新": ["Installation and updates","インストールと更新"],
  "本版支持独立 Python 包及 entry point 注册。安装可信插件需要服务器管理员审核、安装并重建或重启容器，不允许网页上传并执行任意代码。": ["Supports Python packages and entry points. Administrators must review and install trusted plugins and rebuild or restart containers. Arbitrary web uploads and execution are prohibited.","Pythonパッケージとentry pointに対応。管理者が信頼済みプラグインを確認・導入し、コンテナを再構築または再起動します。Webから任意コードを実行できません。"],
  "在线来源只允许在数据采集中心经授权配置、预览及提交任务。": ["Online sources must be authorized, previewed and queued in Collection sources.","オンライン情報源は収集元で許可設定・プレビュー・タスク登録を行います。"],
  "返回插件中心": ["Back to plugins","プラグインに戻る"],
  "配置与状态": ["Configuration and status","設定と状態"],
  "离线执行使用独立无网络容器；安装包仍须由服务器管理员审核，审批不等于恶意代码沙箱。": ["Offline execution uses a networkless container. Packages still require administrator review; approval is not a malicious-code sandbox.","オフライン実行はネットワークのないコンテナを使用します。パッケージの管理者審査は必要で、承認は悪意あるコードのサンドボックスではありません。"],
  "启用插件": ["Enable plugin","プラグインを有効化"],
  "配置 JSON（不要填入密码或令牌）": ["Configuration JSON (no passwords or tokens)","設定JSON（パスワード・トークン禁止）"],
  "配置规范": ["Configuration schema","設定スキーマ"],
  "保存配置": ["Save configuration","設定を保存"],
  "执行插件": ["Run plugin","プラグインを実行"],
  "此插件仅能通过已授权来源配置运行，请前往数据采集中心。": ["This plugin runs only through an authorized source profile. Open Collection sources.","このプラグインは許可済み収集元でのみ実行できます。収集元を開いてください。"],
  "读取资料库前100条并导出": ["Export first 100 catalog entries","カタログの先頭100件を出力"],
  "输入 JSON": ["Input JSON","入力JSON"],
  "输入规范": ["Input schema","入力スキーマ"],
  "预览不写入资料库；导入会重新运行插件。当前仅适用可信插件与小批量资料。": ["Preview does not write records; import reruns the plugin. Use trusted plugins and small batches only.","プレビューは書き込みを行いません。取り込み時は再実行します。信頼済みプラグインと少量データのみ対応。"],
  "预览": ["Preview","プレビュー"],
  "执行并导入": ["Run and import","実行して取り込む"],
  "运行前请保存配置。": ["Save configuration before running.","実行前に設定を保存してください。"],
  "下载 JSON 输出": ["Download JSON output","JSON出力をダウンロード"],
  "预览结果": ["Preview results","プレビュー結果"],
  "运行日志": ["Run log","実行ログ"],
  "扩展资料处理能力。仅加载服务器安装并审核过的插件。": ["Extend metadata processing with server-installed, reviewed plugins only.","サーバーに導入・審査済みのプラグインで資料処理を拡張します。"],
  "＋ 新建来源": ["＋ New source","＋ 収集元を追加"],
  "可用来源接口": ["Available providers","利用可能なプロバイダー"],
  "请先在插件中心启用对应插件，再配置来源；所有新来源默认关闭。": ["Enable the plugin first, then configure a source. New sources are disabled by default.","先にプラグインを有効にし、収集元を設定します。新規収集元は初期状態で無効です。"],
  "配置与预览": ["Configure and preview","設定とプレビュー"],
  "返回": ["Back","戻る"],
  "来源名称": ["Source name","収集元名"],
  "来源插件": ["Provider plugin","収集プラグイン"],
  "当前插件不可用": ["Plugin unavailable","プラグインを利用できません"],
  "采集模式": ["Collection mode","収集モード"],
  "字段选择": ["Select fields","項目を選択"],
  "编号、命名空间和名称必选；其他字段按插件支持范围配置。": ["Identifier, namespace and title are required. Other fields depend on plugin capabilities.","番号・名前空間・名称は必須。他の項目はプラグインの対応範囲で設定します。"],
  "来源优先级（0–100，越大越高）": ["Source priority (0–100, higher is stronger)","収集元の優先度（0–100、大きいほど優先）"],
  "合并策略": ["Merge policy","統合方針"],
  "仅补全（推荐）": ["Fill missing only (recommended)","未入力のみ補完（推奨）"],
  "按优先级更新": ["Update by priority","優先度で更新"],
  "两种策略均保护锁定字段；优先级按字段上次写入时记录的值比较，不自动回溯更新。": ["Both policies protect locked fields. Compare the priority recorded at the last write; no retroactive updates.","どちらもロック済み項目を保護します。前回書き込み時の優先度と比較し、過去の値は自動更新しません。"],
  "来源最小执行间隔（秒）": ["Minimum source interval (seconds)","収集元の最小実行間隔（秒）"],
  "插件参数 JSON（不要填写密钥）": ["Plugin parameters JSON (no secrets)","プラグインパラメータJSON（秘密情報禁止）"],
  "；不可填写任意网址。": ["; arbitrary URLs are not allowed.","。任意のURLは入力できません。"],
  "参数规范": ["Parameter schema","パラメータスキーマ"],
  "确认有权使用该来源资料": ["Confirm authorization to use this source","この収集元の利用許可を確認"],
  "启用来源": ["Enable source","収集元を有効化"],
  "连接验证与数据预览": ["Connection test and preview","接続確認とプレビュー"],
  "在线来源预览将发起受限 HTTPS 请求；离线来源仅为本地试运行。启用来源及插件、保存配置后可预览。": ["Online previews make bounded HTTPS requests; offline previews run locally. Enable source and plugin and save before preview.","オンラインのプレビューは制限付きHTTPS通信、オフラインはローカル試行です。収集元とプラグインを有効にして設定を保存してください。"],
  "指定编号": ["Specific identifier","指定番号"],
  "测试并预览": ["Test and preview","テストとプレビュー"],
  "提交后台导入": ["Queue background import","バックグラウンド取り込みを登録"],
  "独立配置经过审核的数据来源。支持离线插件与服务器登记的授权 JSON 来源、后台导入、定时更新与增量同步。": ["Configure reviewed sources independently: offline plugins, approved JSON feeds, background imports, schedules and incremental sync.","審査済み収集元を個別に設定。オフラインプラグイン、許可済みJSON、バックグラウンド取り込み、定期更新、差分同期に対応します。"],
  "仅使用已审核插件和服务器批准的来源": ["Use only reviewed plugins and approved sources","審査済みプラグインと許可済み収集元のみ使用"],
  "刷新": ["Refresh","更新"],
  "状态": ["Status","状態"],
  "尝试取消": ["Try to cancel","キャンセルを試行"],
  "重新提交": ["Resubmit","再登録"],
  "任务 ID": ["Task ID","タスクID"],
  "开始": ["Start","開始"],
  "结束": ["End","終了"],
  "原任务": ["Original task","元のタスク"],
  "执行日志": ["Execution log","実行ログ"],
  "任务由独立 Worker 执行，关闭网页不会中止已提交任务。支持离线插件与服务器批准的授权 JSON 来源。": ["Workers run tasks independently of the browser. Supports offline plugins and approved JSON feeds.","タスクはブラウザとは独立してWorkerが実行します。オフラインプラグインと許可済みJSONに対応。"],
  "字段来源与保护": ["Field provenance and protection","項目の出典と保護"],
  "手动修改的字段自动锁定。未追踪的旧资料默认保护已有值。": ["Manual edits lock fields. Existing untracked values are protected by default.","手動編集した項目はロックされます。追跡されていない既存値も初期状態で保護されます。"],
  "待审核": ["Pending review","レビュー待ち"],
  "已接受": ["Accepted","承認済み"],
  "已拒绝": ["Rejected","拒否済み"],
  "字段": ["Field","項目"],
  "来源": ["Source","情報源"],
  "选择本页": ["Select page","ページ全体を選択"],
  "选择": ["Select","選択"],
  "记录时原值": ["Recorded original value","記録時の元の値"],
  "建议值": ["Proposed value","提案値"],
  "任务": ["Task","タスク"],
  "接受并锁定": ["Accept and lock","承認してロック"],
  "拒绝建议": ["Reject proposal","提案を拒否"],
  "检查不同来源的字段差异。接受建议将更新并锁定字段；过期建议不能覆盖后续编辑。": ["Review differences across sources. Accepting updates and locks a field; stale proposals cannot overwrite later edits.","収集元間の差異を確認します。承認すると更新・ロックされ、古い提案で後の編集を上書きできません。"],
  "有效作品": ["Active works","有効な作品"],
  "重复编号候选组": ["Potential duplicate groups","重複候補グループ"],
  "重复编号候选": ["Potential duplicate identifiers","重複番号の候補"],
  "跨命名空间的相同规范编号仅是候选，不代表同一作品，不自动删除或合并。": ["Matching identifiers across namespaces are candidates only, not confirmed duplicates. No automatic deletion or merge.","名前空間をまたぐ同じ番号は候補にすぎません。自動削除・統合は行いません。"],
  "来源任务统计": ["Source task statistics","収集元タスク統計"],
  "任务提交时间范围": ["Task submission period","タスク登録期間"],
  "7 天": ["7 days","7日"],
  "30 天": ["30 days","30日"],
  "90 天": ["90 days","90日"],
  "365 天": ["365 days","365日"],
  "成功率 = 成功任务 /（成功 + 失败）；排队、运行、取消不计入分母，自动重试仍视为同一任务。": ["Success rate = succeeded / (succeeded + failed). Queued, running and canceled tasks are excluded; retries count as one task.","成功率＝成功／（成功＋失敗）。待機・実行中・キャンセルは除外し、再試行は同一タスクとして数えます。"],
  "只读检查：缺失字段、重复候选、待审核冲突与来源运行统计。": ["Read-only checks for missing fields, duplicate candidates, pending conflicts and source statistics.","未入力項目・重複候補・競合・収集元統計の読み取り専用チェック。"],
  "有效会话记录": ["Active sessions","有効セッション"],
  "安全配置": ["Security configuration","セキュリティ設定"],
  "私有域名": ["Private domain","プライベートドメイン"],
  "插件边界": ["Plugin boundary","プラグイン境界"],
  "撤销全部会话": ["Revoke all sessions","全セッションを無効化"],
  "任务状态统计": ["Task status counts","タスク状態集計"],
  "心跳为最近循环时间，不代表任务成功或完整服务健康。": ["Heartbeats indicate recent loop activity, not task success or full service health.","ハートビートは最近のループ動作を示し、タスク成功や完全な健全性を保証しません。"],
  "备份与恢复": ["Backup and restore","バックアップと復元"],
  "备份数量": ["Backups","バックアップ数"],
  "校验通过": ["Checksum verified","チェックサム確認済み"],
  "加密备份": ["Encrypted backups","暗号化バックアップ"],
  "宿主机最近报告，不代表调度仍运行或完成恢复验收。": ["Latest host report; not proof of a running schedule or successful recovery.","ホストの最新報告であり、スケジュール稼働や復元成功の証明ではありません。"],
  "服务器端操作，不向网页暴露备份文件、密钥或恢复权限。": ["Server-side operations; archives, keys and restore permissions are not exposed to the web.","サーバー側で操作します。Webにはバックアップ・鍵・復元権限を公開しません。"],
  "恢复前校验并解密，只恢复到新数据库；详见部署文档。": ["Verify and decrypt before restoring only to a new database; see deployment documentation.","検証・復号後、新規データベースにのみ復元します。導入文書を参照してください。"],
  "登录安全审计": ["Sign-in audit","ログイン監査"],
  "仅保存事件类别与时间，不记录密码、IP、令牌或笔记内容。": ["Stores event type and time only, not passwords, IPs, tokens or notes.","イベント種別と時刻のみ記録し、パスワード・IP・トークン・メモは記録しません。"],
  "运行心跳、安全配置和登录审计": ["Heartbeats, security settings and sign-in audit","ハートビート・セキュリティ設定・ログイン監査"],
  "当前为单管理员、本机部署版本；授权在线来源须由服务器登记并验收。": ["Single administrator, local deployment. Online sources require server registration and verification.","単一管理者・ローカル運用。オンライン収集元はサーバーで登録し検証する必要があります。"],
  "主要业务页面已增加翻译；部分动态提示仍保留原文。": ["Main business pages are translated; some dynamic messages remain unchanged.","主要業務画面を翻訳しました。一部の動的メッセージは原文のままです。"],

  "系统安全中心": ["System security", "システムセキュリティ"],
  "首页概览": [
    "Overview",
    "概要"
  ],
  "作品资料库": [
    "Library",
    "作品ライブラリ"
  ],
  "个人空间": [
    "Personal space",
    "マイスペース"
  ],
  "人员": [
    "People",
    "人物"
  ],
  "制作商": [
    "Studios",
    "制作会社"
  ],
  "发行商": [
    "Publishers",
    "出版社"
  ],
  "系列": [
    "Series",
    "シリーズ"
  ],
  "分类标签": [
    "Tags",
    "タグ"
  ],
  "资料来源": [
    "Sources",
    "情報源"
  ],
  "数据中心": [
    "Data center",
    "データ管理"
  ],
  "插件中心": [
    "Plugins",
    "プラグイン"
  ],
  "数据采集中心": [
    "Collection sources",
    "収集元"
  ],
  "后台任务中心": [
    "Background tasks",
    "バックグラウンドタスク"
  ],
  "数据冲突审核": [
    "Review conflicts",
    "競合レビュー"
  ],
  "数据质量中心": [
    "Data quality",
    "データ品質"
  ],
  "系统设置": [
    "Settings",
    "設定"
  ],
  "工作区": [
    "Workspace",
    "ワークスペース"
  ],
  "资料字典": [
    "Catalog",
    "カタログ"
  ],
  "管理工具": [
    "Management",
    "管理ツール"
  ],
  "更多": [
    "More",
    "その他"
  ],
  "关闭": [
    "Close",
    "閉じる"
  ],
  "退出": [
    "Sign out",
    "ログアウト"
  ],
  "主导航": [
    "Main navigation",
    "メインナビゲーション"
  ],
  "跳转至内容": [
    "Skip to content",
    "本文へ移動"
  ],
  "工作台": [
    "Dashboard",
    "ダッシュボード"
  ],
  "资料库概览": [
    "Catalog overview",
    "カタログ概要"
  ],
  "作品资料": [
    "Works",
    "作品"
  ],
  "标签": [
    "Tags",
    "タグ"
  ],
  "归档作品": [
    "Archived works",
    "アーカイブ作品"
  ],
  "收藏作品": [
    "Favorites",
    "お気に入り"
  ],
  "收藏夹": [
    "Collections",
    "コレクション"
  ],
  "待审核冲突": [
    "Pending reviews",
    "未確認の競合"
  ],
  "快速操作": [
    "Quick actions",
    "クイック操作"
  ],
  "打开资料库": [
    "Open library",
    "ライブラリを開く"
  ],
  "数据导入": [
    "Import data",
    "データをインポート"
  ],
  "开始管理": [
    "Get started",
    "管理を始める"
  ],
  "创建字典、录入作品，或从合法持有的结构化资料导入。": [
    "Create catalog entries or import structured metadata you have permission to use.",
    "カタログを作成するか、利用権限のある構造化データを取り込みます。"
  ],
  "登录你的资料空间": [
    "Sign in to your workspace",
    "ワークスペースにログイン"
  ],
  "私有 · 自托管 · 资料管理": [
    "Private · Self-hosted · Metadata",
    "非公開・セルフホスト・資料管理"
  ],
  "管理员账号": [
    "Administrator",
    "管理者アカウント"
  ],
  "密码": [
    "Password",
    "パスワード"
  ],
  "登录中…": [
    "Signing in…",
    "ログイン中…"
  ],
  "登录": [
    "Sign in",
    "ログイン"
  ],
  "检查登录状态…": [
    "Checking session…",
    "ログイン状態を確認中…"
  ],
  "重试": [
    "Retry",
    "再試行"
  ],
  "本机工作区偏好": [
    "Device preferences",
    "端末の設定"
  ],
  "显示主题": [
    "Appearance",
    "外観"
  ],
  "跟随系统": [
    "System",
    "システム設定に従う"
  ],
  "浅色": [
    "Light",
    "ライト"
  ],
  "深色": [
    "Dark",
    "ダーク"
  ],
  "界面语言": [
    "Language",
    "表示言語"
  ],
  "后端版本": [
    "Backend version",
    "バックエンド版"
  ],
  "数据库": [
    "Database",
    "データベース"
  ],
  "当前为单管理员、本机部署版本；真实在线来源仍待接入。": [
    "Single administrator, local deployment. Online providers are not connected yet.",
    "単一管理者・ローカル運用。オンライン情報源は未接続です。"
  ],
  "安装到主屏幕": [
    "Install on home screen",
    "ホーム画面に追加"
  ],
  "在 iPhone/iPad 的 Safari 分享菜单选择“添加到主屏幕”。其他浏览器可使用安装菜单（若支持）。": [
    "In Safari on iPhone/iPad, use Share → Add to Home Screen. Other browsers may offer an install menu.",
    "iPhone/iPad の Safari で共有 → ホーム画面に追加。他のブラウザではインストールメニューを使用できます。"
  ],
  "安装应用": [
    "Install app",
    "アプリをインストール"
  ],
  "已在独立窗口运行": [
    "Running in standalone mode",
    "スタンドアロンで実行中"
  ],
  "安装需要 HTTPS 或 localhost 安全上下文；当前不开放公网。": [
    "Installation requires HTTPS or localhost. Public deployment is not enabled.",
    "インストールには HTTPS または localhost が必要です。一般公開は未対応です。"
  ],
  "离线时仅显示连接提示，不缓存私人资料。": [
    "Offline mode shows a connection notice only; private data is not cached.",
    "オフライン時は接続案内のみ表示し、個人資料をキャッシュしません。"
  ],
  "语言覆盖导航、首页、登录、设置及公共状态；业务表单仍以中文为主。": [
    "Navigation, dashboard, sign-in, settings and shared states are translated. Business forms remain mainly Chinese.",
    "ナビゲーション・概要・ログイン・設定・共通状態に対応。業務フォームは主に中国語です。"
  ],
  "正在加载…": [
    "Loading…",
    "読み込み中…"
  ],
  "没有符合条件的资料。": [
    "No matching records.",
    "該当する資料がありません。"
  ],
  "上一页": [
    "Previous",
    "前へ"
  ],
  "下一页": [
    "Next",
    "次へ"
  ],
  "第 {page} 页": [
    "Page {page}",
    "{page} ページ"
  ],
  "网络已断开，重新连接后刷新页面。": [
    "Offline. Reconnect and refresh the page.",
    "オフラインです。再接続してページを更新してください。"
  ],
  "浏览、搜索和维护独立资料。": [
    "Browse, search and maintain your catalog.",
    "資料の閲覧・検索・管理。"
  ],
  "＋ 新增资料": [
    "＋ New entry",
    "＋ 新規資料"
  ],
  "列表视图": [
    "List view",
    "リスト表示"
  ],
  "网格视图": [
    "Grid view",
    "グリッド表示"
  ],
  "检索资料": [
    "Searching catalog",
    "資料を検索"
  ],
  "匹配 {n} 条": [
    "{n} results",
    "{n} 件"
  ],
  "日期未填写": [
    "No date",
    "日付未設定"
  ],
  "已归档": [
    "Archived",
    "アーカイブ済み"
  ],
  "返回资料库": [
    "Back to library",
    "ライブラリに戻る"
  ],
  "作品详情": [
    "Work details",
    "作品詳細"
  ],
  "个人记录": [
    "Personal record",
    "個人記録"
  ],
  "修改历史": [
    "Revision history",
    "変更履歴"
  ],
  "数据概览": [
    "Data overview",
    "データ概要"
  ]
}
export function readPreference(key:string,fallback:string){try{return localStorage.getItem(key)??fallback}catch{return fallback}}
export function writePreference(key:string,value:string){try{localStorage.setItem(key,value)}catch{/* private browsing may reject persistence */}}
export function initialLocale():Locale{const s=readPreference('javarchive-locale','zh-CN');return s==='en'||s==='ja'?s:'zh-CN'}
const LocaleContext=createContext<Locale>('zh-CN')
export function LocaleProvider({locale,children}:{locale:Locale;children:ReactNode}){return <LocaleContext.Provider value={locale}>{children}</LocaleContext.Provider>}
export function useT(){const locale=useContext(LocaleContext);return (key:string,values:Record<string,string|number>={})=>{
  const pair=Object.hasOwn(translations,key)?translations[key]:undefined;const text=locale==='zh-CN'||!pair?key:pair[locale==='en'?0:1]
  return text.replace(/\{(\w+)\}/g,(_,name:string)=>String(values[name]??'{'+name+'}'))
}}
