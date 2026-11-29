import { createContext, useContext } from 'react'
import type { ReactNode } from 'react'
export type Locale='zh-CN'|'en'|'ja'
const translations:Record<string,[string,string]>={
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
